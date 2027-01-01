""" """

from __future__ import annotations

import sys

try:
    import argparse
    import csv
    import functools
    import hashlib
    import os
    import time
    from dataclasses import KW_ONLY, dataclass
    from pathlib import Path
    from typing import Final, NoReturn

    import duckdb
    import httpx2
    import stamina
    from rich.text import Text

    # Without a src setting, Ruff only looks in ./ and ./src at the repo root. Your package is
    # in foundations/src/learning_journey, so the root config can't see it. Ruff then treats
    # learning_journey like any outside library and wants it in the same group as duckdb and
    # rich, sorted alphabetically. That's why it flags the whole block.
    from learning_journey import cli
    from learning_journey.errors import (
        AppError,
        DataContractError,
        InputNotFoundError,
        ResourceBusyError,
        SourceUnavailableError,
    )
    from learning_journey.logging_setup import get_logger
    from learning_journey.paths import MESH_DB, RAW_DATA_MESH_DIR
except ImportError as e:
    sys.exit(f"Error: missing module. Details: {e}")

log = get_logger(__name__)

COMMAND: Final[str] = "load_dbt_mesh_duckdb"

# The oldest DuckDB that must open market.duckdb is the driver bundled in
# dbt 2.0.11 (reads storage 64-68 = DuckDB ≤ 1.5.x). Remove when dbt ships a 2.0 driver.
DUCKDB_STORAGE_VERSION: Final[str] = "v1.5.0"

NO_CSV_HINT: Final[str] = "Rerun without --offline to download the CSV files."

# dbt's public demo bucket, over plain HTTPS: anonymous reads, no AWS credentials.
BASE_URL: Final[str] = "https://dbt-learn-sample-data.s3.amazonaws.com"

# Fail fast when the server is unreachable (connect), but give a slow transfer
# room between chunks (read). httpx's default is 5 s for every phase.
HTTP_TIMEOUT: Final[httpx2.Timeout] = httpx2.Timeout(30.0, connect=5.0)

# Statuses that mean "try again later". Every other 4xx is permanent.
TRANSIENT_STATUS: Final[frozenset[int]] = frozenset({408, 429, 500, 502, 503, 504})

USER_AGENT: Final[str] = f"learning-journey/{COMMAND}"


@dataclass(frozen=True, slots=True)
class RawTable:
    """ """

    name: str
    _: KW_ONLY
    schema: str
    file: str
    sha256: str
    columns: dict[str, str]

    @property
    def url(self) -> str:
        """Return the file's download URL: `BASE_URL` plus the file name."""
        return f"{BASE_URL}/{self.file}"


# Explicit column types are a data contract at the point where data enters the warehouse.
# Same query works from dbt models. DuckDB keeps your capitalization but ignores it
# when matching names in a SQL query.
#
# sha256 values come from real downloaded files CSV files using ->
# 'shasum -a 256 courses/dbt_fundamentals/data/raw/*.csv'
TABLES: Final[tuple[RawTable, ...]] = (
    RawTable(
        "customers",
        schema="jaffle_shop",
        file="raw_customers.csv",
        sha256="a17def310a48f35580812f07bc612147ef367059c9c6d268304068ad76e2462e",
        columns={
            "id": "VARCHAR",
            "name": "VARCHAR",
        },
    ),
    RawTable(
        "orders",
        schema="jaffle_shop",
        file="raw_orders.csv",
        sha256="b7c82ea303d069419f4b4eb53d70e1c7ce2aab486c5d2612dada3f34e112a954",
        columns={
            "id": "VARCHAR",
            "customer": "VARCHAR",
            "ordered_at": "TIMESTAMP",
            "store_id": "VARCHAR",
            "subtotal": "BIGINT",
            "tax_paid": "BIGINT",
            "order_total": "BIGINT",
        },
    ),
    RawTable(
        "items",
        schema="jaffle_shop",
        file="raw_items.csv",
        sha256="2d9d6a9d8094f6ec434b7605696124b5996b5662f22115daf5f58d6c70c987ca",
        columns={
            "id": "VARCHAR",
            "order_id": "VARCHAR",
            "sku": "VARCHAR",
        },
    ),
    RawTable(
        "products",
        schema="jaffle_shop",
        file="raw_products.csv",
        sha256="6ac0544933ec6c765ba78f6115907a3ed6a2708e3b72a8831c1152ac48c933a7",
        columns={
            "sku": "VARCHAR",
            "name": "VARCHAR",
            "type": "VARCHAR",
            "price": "BIGINT",
            "description": "VARCHAR",
        },
    ),
    RawTable(
        "stores",
        schema="jaffle_shop",
        file="raw_stores.csv",
        sha256="ea638961032bf0d0ed04182e45876b069e0d6bb5d88cf6d13fa33669d8a8c408",
        columns={
            "id": "VARCHAR",
            "name": "VARCHAR",
            "opened_at": "TIMESTAMP",
            "tax_rate": "BIGINT",
        },
    ),
    RawTable(
        "supplies",
        schema="jaffle_shop",
        file="raw_supplies.csv",
        sha256="64296bc504c7c21f316b1529ed02d2e33a1a063f649166867f48a72e39014602",
        columns={
            "id": "VARCHAR",
            "name": "VARCHAR",
            "cost": "BIGINT",
            "perishable": "BOOLEAN",
            "sku": "VARCHAR",
        },
    ),
)


@dataclass(frozen=True, slots=True, kw_only=True)
class FileFetch:
    """Record what the fetch step did for one file (downloaded, or cached copy reused)."""

    file: str
    downloaded: bool
    size_bytes: int


# The four dataclasses (RawTable, TableLoad, …) have only per-instance
# data, so they have no ClassVar. If one ever needs a shared constant,
# mark it ClassVar, or @dataclass will turn it into a constructor parameter.
@dataclass(frozen=True, slots=True)
class TableLoad:
    """Record what one table load produced.

    A typed result instead of a list of mixed types.

    Parameters
    ----------
    table : str
        Table name inside `schema`.
    rows : int
        Number of rows loaded.
    """

    table: str
    schema: str
    rows: int


@dataclass(frozen=True, slots=True, kw_only=True)
class LoadReport:
    """Record what the whole run produced.

    Parameters
    ----------
    db_path : Path
        The DuckDB file that was written.
    storage_version : str or None
        The file's storage format as DuckDB reports it, e.g. ``"v1.5.0+"``.
    tables : tuple[TableLoad, ...]
        One entry per loaded table, in load order.
    duration_s : float
        Wall-clock time of the load, in seconds.
    """

    db_path: Path
    storage_version: str | None
    tables: tuple[TableLoad, ...]
    duration_s: float


@dataclass(frozen=True, slots=True, kw_only=True)
class LoaderArgs:
    """Hold the parsed CLI arguments with real types.

    Converts ``argparse.Namespace``, whose attributes are typed as ``Any``, into a
    fully typed, immutable dataclass, so Pyright checks every ``args.*`` access.

    Parameters
    ----------
    data_dir : Path
        Directory containing the seed CSV files.
    db : Path
        DuckDB database file to create or update.
    verbose : int
        Number of ``-v`` flags (0, 1 or 2+).
    log_file : Path or None
        JSON log file path, or None to keep no log file.
    traceback : bool
        Print a full traceback on an unexpected error.
    """

    data_dir: Path
    db: Path
    verbose: int
    log_file: Path | None
    traceback: bool
    refresh: bool
    offline: bool
    durable: bool


# The gap it closes: Apple's documentation explains that fsync() gets your data to the drive,
# but the drive may wait a long time before physically saving it. F_FULLFSYNC asks the drive
# to save everything it's holding. YES, for daya you can't recreate.
# Why it's slower: it empties the drive's entire queue, not just your file. So it waits on
# every program's pending writes, not only yours.
def _sync_file(fd: int, *, durable: bool) -> str:
    """Push a file's bytes from the OS cache to the drive, and wait until done.

    Returns the method that ran ("F_FULLFSYNC" or "fsync") for the log.
    Call f.flush() before this, so Python's own buffer has reached the OS.
    """
    # ③ OS cache for descriptor → drive, survives crash/power cut
    if durable and sys.platform == "darwin":
        import fcntl  # Unix-only module, so imported inside the macOS branch

        try:
            # "fcntl" is short for "file control". You give it the same descriptor
            # number from f.fileno() plus a command number, and F_FULLFSYNC is one
            # of those commands.
            fcntl.fcntl(fd, fcntl.F_FULLFSYNC)
            return "F_FULLFSYNC"
        except OSError as exc:
            # The fallback: some file systems and external drives refuse the
            # command and raise OSError.
            log.warning("full_fsync_unsupported", errno=exc.errno, fallback="fsync")
    os.fsync(fd)
    return "fsync"


# The folder sync: a folder is a small file that lists names, and a rename changes that list.
# The change sits in the cache like any other write, so the folder needs its own sync.
def _sync_dir(path: Path, *, durable: bool) -> None:
    """Make a rename inside `path` survive a crash by syncing the folder itself."""
    if sys.platform == "win32":
        return  # Windows cannot open a folder this way
    fd = os.open(path, os.O_RDONLY)
    try:
        _sync_file(fd, durable=durable)
    finally:
        os.close(fd)


# Pyright looks at your open() arguments to decide what kind of file object
# you get back. Plain "rb" gives a binary reader, which file_digest accepts.
# Python refuses newline or encoding on a file opened in binary mode, with
# a ValueError. The type checker caught that before it happened.
def _sha256(path: Path) -> str:
    """Return the file's SHA-256 as 64 hex characters (what `shasum -a 256` prints)."""
    with path.open("rb") as f:
        # SHA-256 turns any bytes into a 64-character fingerprint. The same bytes always give
        # the same fingerprint; change one byte and the fingerprint is completely different.
        # file_digest does that reading loop for you, for a file that's already on disk.
        return hashlib.file_digest(f, "sha256").hexdigest()


# A fingerprint mismatch or a 404 makes _is_transient say no, so stamina passes the error
# on immediately with no retries.
def _is_transient(exc: BaseException) -> bool:
    """Return True if a failed download is worth retrying (stamina's `on` hook)."""
    if isinstance(exc, httpx2.HTTPStatusError):
        return exc.response.status_code in TRANSIENT_STATUS
    return isinstance(exc, httpx2.TransportError)  # timeouts, resets, DNS


# When _download raises an error and _is_transient says yes, stamina waits and calls _download
# again, up to 4 attempts within 60 seconds in total. Each wait is longer than the last, with
# some randomness added, and the retries stop at whichever limit comes first, number of attempts
# or total time. In the installed version the wait starts at 0.1 s, doubles each time up to 5 s,
# and adds up to 1 s of randomness. The randomness stops many programs from all retrying at
# the same moment. If all retries fail, the last exception is let through.
#
# stamina logs each retry to structlog and to standard logging automatically, so with -v you'll
# see a stamina.retry_scheduled event in your existing log format.
@stamina.retry(on=_is_transient, attempts=4, timeout=60.0)
def _download(client: httpx2.Client, t: RawTable, dest: Path, *, durable: bool = False) -> int:
    """Download one file to `<file>.part`, verify its SHA-256, then rename it into place."""
    part = dest.with_name(f"{dest.name}.part")

    # hashlib.sha256() starts an empty fingerprint.
    digest, size = hashlib.sha256(), 0

    try:
        # client.stream("GET", url) reads the reply in pieces with
        # iter_bytes() instead of loading it all into memory.
        with client.stream("GET", t.url) as response:
            # raise_for_status() raises HTTPStatusError when the server answers
            # with an error (4xx/5xx). When there's no proper answer at all
            # (a timeout, a dropped connection, a DNS failure), httpx2 raises
            # TransportError. Both belong to HTTPError, which is what
            # fetch_all catches.
            response.raise_for_status()
            with part.open("wb") as f:  # the OS gives f a descriptor, e.g. 7
                for chunk in response.iter_bytes():
                    f.write(chunk)  # ① into Python's buffer, memory inside your program
                    # .update(chunk) feeds it the file piece by piece, with
                    # the same result as feeding the whole file at once.
                    digest.update(chunk)
                    size += len(chunk)
                # fsync can only write what the operating system already has. Without flush(),
                # the last chunk may still be sitting in Python's buffer, and fsync would
                # save an incomplete file.
                f.flush()  # ② Python's buffer → OS cache, memory the operating system manages
                synced = time.perf_counter()
                method = _sync_file(f.fileno(), durable=durable)  # replaces os.fsync(f.fileno())
                log.info(
                    "file_synced",
                    file=t.file,
                    method=method,
                    sync_ms=round((time.perf_counter() - synced) * 1000, 2),
                )

        found = digest.hexdigest()
        if found != t.sha256:
            rejected = part.replace(dest.with_name(f"{dest.name}.rejected"))
            raise DataContractError(
                f"{t.file} does not match its pinned SHA-256",
                hint="Compare the .rejected file with the cached copy. If the change "
                "is expected, update sha256 in TABLES.",
                details={"url": t.url, "expected": t.sha256, "found": found, "kept": str(rejected)},
            )
        part.replace(dest)  # rename only once the bytes are on the drive
        if durable:
            _sync_dir(dest.parent, durable=durable)  # make the rename itself durable
    finally:
        part.unlink(missing_ok=True)

    return size


# - When a program opens a file, the operating system hands back a small number to identify it.
#   These numbers are called file descriptors. 0, 1 and 2 are usually input, output and error
#   output, and each file you open after that gets 3, 4, 5 and so on.
# - A Python file object f is a convenient wrapper around that number, and fileno() returns the
#   number inside it. Try print(f.fileno()) inside the with block; you'll see something like 7.
# - os functions pass your request straight to the operating system, which only understands those
#   numbers, not Python objects. That's why it's os.fsync(f.fileno()).


def _fetch_error(t: RawTable, exc: httpx2.HTTPError) -> AppError:
    """Turn the last download failure into an expected error the user can act on."""
    if isinstance(exc, httpx2.HTTPStatusError) and not _is_transient(exc):
        status = exc.response.status_code
        return InputNotFoundError(
            f"{t.file} is not available at its source URL (HTTP {status})",
            hint="Check BASE_URL and the file name in TABLES. "
            "S3 answers 403 for a file that does not exist.",
            details={"url": t.url, "status": status},
        )
    return SourceUnavailableError(
        f"Could not download {t.file}, even after retrying",
        hint="Check you connection and rerun, or use --offline with the cached files.",
        details={"url": t.url, "error": type(exc).__name__},
    )


def _http_client() -> httpx2.Client:
    """Build the one client the fetch step shares (timeouts, User-Agent, no own retries)."""
    # httpx.Client holds your settings (timeouts, headers) and reuses one connection
    # for all three files. Using it with 'with' closes the connection at the end.
    return httpx2.Client(timeout=HTTP_TIMEOUT, headers={"User-Agent": USER_AGENT})


def fetch_all(
    data_dir: Path,
    client: httpx2.Client,
    *,
    refresh: bool = False,
    offline: bool = False,
    durable: bool = False,
) -> tuple[FileFetch, ...]:
    """Make sure every file in `TABLES` is in `data_dir` and matches its pinned SHA-256."""
    if refresh and offline:
        raise ValueError("refresh and offline cannot both be True")

    fetches: list[FileFetch] = []
    for t in TABLES:
        dest = data_dir / t.file
        cached = _sha256(dest) if dest.is_file() and not refresh else None

        if cached == t.sha256:
            log.debug("file_cached", file=t.file)
            fetches.append(FileFetch(file=t.file, downloaded=False, size_bytes=dest.stat().st_size))
            continue

        if offline:
            if cached is None:
                raise InputNotFoundError(
                    f"CSV file not found: {t.file}",
                    hint=NO_CSV_HINT,
                    details={"path": str(dest)},
                )
            raise DataContractError(
                f"{t.file} does not match its pinned SHA-256",
                hint="Rerun without --offline to download a fresh copy.",
                details={"path": str(dest), "expected": t.sha256, "found": cached},
            )

        if cached is not None:
            log.warning("file_replaced", file=t.file, reason="sha256 mismatch")

        data_dir.mkdir(parents=True, exist_ok=True)
        started = time.perf_counter()
        try:
            size = _download(client, t, dest, durable=durable)
        except httpx2.HTTPError as exc:
            raise _fetch_error(t, exc) from exc

        log.info(
            "file_downloaded",
            file=t.file,
            bytes=size,
            sha256=t.sha256[:12],
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
        fetches.append(FileFetch(file=t.file, downloaded=True, size_bytes=size))

    return tuple(fetches)


def _check_header(path: Path, expected: list[str]) -> None:
    """Fail fast if the generator's header drifted from the contract.

    Parameters
    ----------
    path : Path
        The CSV file to check.
    expected : list[str]
        Column names in contract order.

    Raises
    ------
    DataContractError
        If the header differs from `expected` in names, order or count,
        including an empty file.

    Notes
    -----
    ``read_csv(columns=...)`` maps by *position*, so without this check a
    reordered or renamed column would load silently into the wrong field.
    """
    # utf-8-sig removes a BOM if there is one and changes nothing if
    # there isn't, so it's safe to use always.
    with path.open(encoding="utf-8-sig", newline="") as f:
        header = next(csv.reader(f), list[str]())
    if header != expected:
        header_repr = ", ".join(repr(word) for word in header)
        raise DataContractError(
            f"{path.name} does not match its column contract",
            hint="Regenerate the csv files, or update TABLES if the contract changed on purpose.",
            details={
                "expected": ", ".join(repr(word) for word in expected),
                "found": header_repr or "(empty file)",
            },
        )
    log.debug("header_checked", file=path.name, columns=len(header))


def _validate_inputs(seed_dir: Path) -> None:
    """Check every seed file before touching the database.

    Parameters
    ----------
    seed_dir : Path
        Directory expected to contain every file listed in `TABLES`.

    Raises
    ------
    InputNotFoundError
        If `seed_dir` or any seed file is missing.
    DataContractError
        If any file's header breaks its contract (see `check_header`).
    """
    if not seed_dir.is_dir():
        raise InputNotFoundError(
            "CSV data directory does not exist",
            hint=NO_CSV_HINT,
            details={"data_dir": str(seed_dir)},
        )
    for t in TABLES:
        path = seed_dir / t.file
        if not path.is_file():
            raise InputNotFoundError(
                f"CSV file not found: {t.file}",
                hint=NO_CSV_HINT,
                details={"path": str(path)},
            )
        _check_header(path, list(t.columns))


def _connect(dbt_path: Path) -> duckdb.DuckDBPyConnection:
    """Open the DuckDB file in the storage format dbt's driver can read.

    Parameters
    ----------
    dbt_path : Path
        The database file; created if it does not exist.

    Returns
    -------
    duckdb.DuckDBPyConnection
        An open connection. Use it as a context manager so it gets closed.

    Raises
    ------
    ResourceBusyError
        If another process holds a lock on the file.
    duckdb.IOException
        For any other I/O failure, re-raised unchanged so the error boundary
        reports it as unexpected.

    Notes
    -----
    Python keeps DuckDB 2.0 and simply creates the file in the older format
    (`DUCKDB_STORAGE_VERSION`), so dbt's DuckDB 1.5 can read it.
    """
    try:
        return duckdb.connect(
            str(dbt_path), config={"storage_compatibility_version": DUCKDB_STORAGE_VERSION}
        )
    except duckdb.IOException as exc:
        if "lock" not in str(exc).lower():
            raise
        raise ResourceBusyError(
            f"{dbt_path.name} is locked by another process",
            hint="Close whatever holds it open (dbt extension, DuckDB UI, a notebook), then rerun.",
            details={"db": str(dbt_path)},
        ) from exc


def _load_table(con: duckdb.DuckDBPyConnection, t: RawTable, path: Path) -> TableLoad:
    """Create or replace one raw table from its CSV.

    Parameters
    ----------
    con : duckdb.DuckDBPyConnection
        Connection with an open transaction.
    t : RawTable
        The table and its column contract.
    path : Path
        The CSV file to load.

    Returns
    -------
    TableLoad
        The table name and the number of rows loaded.

    Raises
    ------
    DataContractError
        If a value does not fit its declared type, or the file has no data rows.

    Notes
    -----
    * Identifiers come from the `TABLES` constant (trusted); values are bound
        as parameters, never formatted into the SQL.
    * ``create or replace`` makes reruns idempotent: same result every time.
    * ``_source_file`` and ``_loaded_at`` record lineage and enable dbt source
        freshness checks later.
    * ``raise ... from exc`` keeps DuckDB's original error in the traceback chain.
    * The shrink check runs inside the same transaction, so when it fails, load_all
        rolls back and the previous table is left untouched.
    """
    loaded_at = "_batched_at" if t.name == "payment" else "_etl_loaded_at"
    try:
        con.execute(
            f"""
                    create or replace table {t.schema}.{t.name} as
                    select *,
                           $file               as _source_file,
                           current_timestamp   as {loaded_at}
                    from read_csv($path, header = true, columns = $cols)
                    """,
            {"path": str(path), "cols": t.columns, "file": t.file},
        )
    except (duckdb.ConversionException, duckdb.InvalidInputException) as exc:
        raise DataContractError(
            f"{t.file} has a value that does not fit its declared column type.",
            hint="Fix the value in the file, or the type in TABLE if the contract "
            "changed on purpose.",
            details={"table": t.name, "duckdb_error": str(exc).splitlines()[0]},
        ) from exc

    row = con.execute(f"select count(*) from {t.schema}.{t.name}").fetchone()
    rows = row[0] if row else 0
    if rows == 0:
        raise DataContractError(
            f"{t.file} has a header but no data rows",
            hint=NO_CSV_HINT,
            details={"table": t.name},
        )

    log.info("table_loaded", schema=t.schema, table=t.name, rows=rows)

    return TableLoad(table=t.name, schema=t.schema, rows=rows)


def load_all(seed_dir: Path, db_path: Path) -> LoadReport:
    """Load every table in one transaction: all tables update, or none do.

    Parameters
    ----------
    seed_dir : Path
        Directory containing the seed CSV files.
    db_path : Path
        DuckDB database file to create or update; parent folders are created.

    Returns
    -------
    LoadReport
        What was loaded, the file's storage version and how long it took.

    Raises
    ------
    InputNotFoundError
        If the seed directory or a seed file is missing.
    DataContractError
        If a file breaks its header, type or row-count contract.
    ResourceBusyError
        If another process holds a lock on `db_path`.

    Notes
    -----
    Every input is validated before the database is opened. On any failure,
    Ctrl-C included (hence ``except BaseException``), the transaction is rolled
    back and the error is re-raised with a bare ``raise``, which keeps its
    original traceback.
    """
    started = time.perf_counter()

    _validate_inputs(seed_dir)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    loads: list[TableLoad] = []

    # In DuckDB, statements are auto-committed by default. That means, for example,
    # a standalone create table statement will be committed as soon as the statement
    # finishes executing. To combine multiple statements in a transaction, you must
    # explicitly begin a transaction.
    with _connect(db_path) as con:
        con.begin()
        try:
            for t in TABLES:
                con.execute(f"create schema if not exists {t.schema}")
                loads.append(_load_table(con, t, seed_dir / t.file))
            storage = con.execute(
                "select tags['storage_version'] from duckdb_databases() "
                "where database_name = current_database()"
            ).fetchone()
            con.commit()
        except BaseException:
            con.rollback()
            raise

    report = LoadReport(
        db_path=db_path,
        storage_version=str(storage[0]) if storage else None,
        tables=tuple(loads),
        duration_s=time.perf_counter() - started,
    )
    log.info(
        "load_committed",
        db=str(db_path),
        tables=len(report.tables),
        schemas=len({t.schema for t in report.tables}),
        rows=sum(t.rows for t in report.tables),
        storage_version=report.storage_version,
        duration_ms=round(report.duration_s * 1000),
    )

    return report


def render_report(report: LoadReport, fetches: tuple[FileFetch, ...]) -> None:
    """Print the one-line, green success summary to stdout.

    Per-table detail is the ``table_loaded`` log event (shown with ``-v``), not
    a table on screen (cli-patterns.md, decision D9).

    Parameters
    ----------
    report : LoadReport
        The result of `load_all`.
    """
    cli.section("Downloaded and Cached")
    downloaded = sum(f.downloaded for f in fetches)
    cli.out.print(
        Text.assemble(
            ("Downloaded ", "bold cyan"),
            (f"{downloaded} files"),
        ),
        soft_wrap=True,
    )
    cli.out.print(
        Text.assemble(
            ("Cached ", "bold cyan"),
            (f"{len(fetches) - downloaded} files"),
        ),
        soft_wrap=True,
    )

    cli.section("Tables")
    for t in report.tables:
        cli.out.print(
            f"[bold green]Loaded[/]  {t.schema}.{t.table}, rows: {t.rows:,}", soft_wrap=True
        )

    cli.section("Execution Summary")
    cli.out.print(
        Text.assemble(
            ("[Succeeded] >> ", "bold green"),
            (f"Loaded {len(report.tables)} tables into {report.db_path.name} "),
            (f"[{report.duration_s:.2f}s] (storage {report.storage_version})", "dim"),
        ),
        soft_wrap=True,
    )


def _load_and_report(args: LoaderArgs) -> None:
    """Load the seed files and print the summary; the command `cli.run` executes.

    Parameters
    ----------
    args : LoaderArgs
        The parsed CLI arguments.
    """
    data_dir = args.data_dir.resolve()
    with _http_client() as client:
        fetches = fetch_all(
            data_dir, client, refresh=args.refresh, offline=args.offline, durable=args.durable
        )
    render_report(load_all(data_dir, args.db.resolve()), fetches)


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser.

    Returns
    -------
    argparse.ArgumentParser
        The parser with ``--data-dir``, ``--db`` and the shared ``-v``,
        ``--log-file`` and ``--traceback`` flags.
    """
    parser = argparse.ArgumentParser(
        prog=COMMAND, description=__doc__.splitlines()[0] if __doc__ else None
    )

    parser.add_argument(
        "--data-dir",
        type=Path,
        default=RAW_DATA_MESH_DIR,
        help="Directory with the CSV files. Default: %(default)s",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=MESH_DB,
        help="DuckDB database file to create or update. Default: %(default)s",
    )

    download = parser.add_argument_group("download")
    mode = download.add_mutually_exclusive_group()
    mode.add_argument(
        "--refresh",
        action="store_true",
        help="Download every file again, even if the cached copy matches its SHA-256.",
    )
    mode.add_argument(
        "--offline",
        action="store_true",
        help="Never use the network; fail if a file is missing or does not match its SHA-256.",
    )
    download.add_argument(
        "--durable",
        action="store_true",
        help="Sync downloads with the strongest method (F_FULLFSYNC on macOS). Slower.",
    )

    cli.add_observability_args(parser)

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the loader as a command-line program.

    Parameters
    ----------
    argv : list[str] or None, optional
        Arguments without the program name. Default is None, which reads
        ``sys.argv[1:]``; tests pass a list instead.

    Returns
    -------
    int
        The process exit code (an `learning_journey.errors.ExitCode` value).

    Notes
    -----
    Order matters: parse arguments first (bad flags exit with 2 before anything
    runs), then hand over to `learning_journey.cli.run`, which configures
    logging and runs the command inside the error boundary.
    """
    ns = build_parser().parse_args(argv)
    args = LoaderArgs(
        data_dir=ns.data_dir,
        db=ns.db,
        verbose=ns.verbose,
        log_file=ns.log_file,
        traceback=ns.traceback,
        refresh=ns.refresh,
        offline=ns.offline,
        durable=ns.durable,
    )

    cli.out.print(Text.assemble(("Command ", "bold green"), COMMAND))

    # partial(func, *args, **kwargs) returns a new function with some arguments
    # already filled in. Calling it later calls func with those saved arguments
    # plus any new ones.
    #   p = functools.partial(load, "seed-dir", dry_run=True)
    #   p()          # runs load("seed-dir", dry_run=True)
    #   p.func, p.args, p.keywords   # -> load, ('seed-dir',), {'dry_run': True}
    return cli.run(
        functools.partial(_load_and_report, args),
        name=COMMAND,
        verbosity=args.verbose,
        log_file=args.log_file,
        show_traceback=args.traceback,
    )


def cli_entry() -> NoReturn:
    """Console-script entry point. Calls main() and exits with its code.

    Notes
    -----
    Declared as ``NoReturn`` because ``sys.exit`` always raises
    ``SystemExit``. Referenced by ``[project.scripts]`` in
    ``pyproject.toml``.
    """
    sys.exit(main())
    # # any code here would be flagged as unreachable by the type checker
    # sys.exit() raises SystemExit — it never returns control. The NoReturn type tells
    # the type checker (and human readers) "no code after this line will execute."


if __name__ == "__main__":
    cli_entry()


# Why one bundled function instead of run(func, *args): the separate style, as in
# call_soon(callback, *args), works for positional arguments. But run has its own
# keyword options (name, log_file, show_traceback), and those could clash with the
# command's keywords. The asyncio docs give the same advice: If you want to pass
# keywords to your callback, use functools.partial. With partial, run's own signature
# stays clean: one function to call, plus run's settings.
