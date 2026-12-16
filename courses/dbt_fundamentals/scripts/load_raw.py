""" """

from __future__ import annotations

import sys

try:
    import argparse
    import csv
    import functools
    import time
    from dataclasses import KW_ONLY, dataclass
    from pathlib import Path
    from typing import Final, NoReturn

    import duckdb
    from rich.text import Text

    # Without a src setting, Ruff only looks in ./ and ./src at the repo root. Your package is
    # in foundations/src/learning_journey, so the root config can't see it. Ruff then treats
    # learning_journey like any outside library and wants it in the same group as duckdb and
    # rich, sorted alphabetically. That's why it flags the whole block.
    from learning_journey import cli
    from learning_journey.errors import DataContractError, InputNotFoundError, ResourceBusyError
    from learning_journey.logging_setup import get_logger
    from learning_journey.paths import FUND_DB, RAW_DATA_FUND_DIR
except ImportError as e:
    sys.exit(f"Error: missing module. Details: {e}")

log = get_logger(__name__)

COMMAND: Final[str] = "load_dbt_fundamentals_duckdb"

# The oldest DuckDB that must open market.duckdb is the driver bundled in
# dbt 2.0.11 (reads storage 64-68 = DuckDB ≤ 1.5.x). Remove when dbt ships a 2.0 driver.
DUCKDB_STORAGE_VERSION: Final[str] = "v1.5.0"

NO_CSV_HINT: Final[str] = "Download the CSV files from dbt's public demo links."


@dataclass(frozen=True, slots=True)
class RawTable:
    """ """

    name: str
    _: KW_ONLY
    schema: str
    file: str
    columns: dict[str, str]


# Explicit column types are a data contract at the point where data enters the warehouse.
# Same query works from dbt models. DuckDB keeps your capitalization but ignores it
# when matching names in a SQL query.
TABLES: Final[tuple[RawTable, ...]] = (
    RawTable(
        "customers",
        schema="jaffle_shop",
        file="jaffle_shop_customers.csv",
        columns={
            "ID": "BIGINT",
            "FIRST_NAME": "VARCHAR",
            "LAST_NAME": "VARCHAR",
        },
    ),
    RawTable(
        "orders",
        schema="jaffle_shop",
        file="jaffle_shop_orders.csv",
        columns={
            "ID": "BIGINT",
            "USER_ID": "BIGINT",
            "ORDER_DATE": "DATE",
            "STATUS": "VARCHAR",
        },
    ),
    RawTable(
        "payment",
        schema="stripe",
        file="stripe_payments.csv",
        columns={
            "ID": "BIGINT",
            "ORDERID": "BIGINT",
            "PAYMENTMETHOD": "VARCHAR",
            "STATUS": "VARCHAR",
            "AMOUNT": "BIGINT",
            "CREATED": "DATE",
        },
    ),
)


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


def render_report(report: LoadReport) -> None:
    """Print the one-line, green success summary to stdout.

    Per-table detail is the ``table_loaded`` log event (shown with ``-v``), not
    a table on screen (cli-patterns.md, decision D9).

    Parameters
    ----------
    report : LoadReport
        The result of `load_all`.
    """
    cli.out.print(
        Text.assemble(
            (
                f"[succeeded] Loaded {len(report.tables)} "
                f"tables into {report.db_path.name} "
                f"in {report.duration_s:.2f}s (storage {report.storage_version})",
                "bold green",
            ),
        )
    )

    for t in report.tables:
        cli.out.print(f"    [green]Loaded[/] {t.schema}.{t.table}, rows: {t.rows:,}")


def _load_and_report(args: LoaderArgs) -> None:
    """Load the seed files and print the summary; the command `cli.run` executes.

    Parameters
    ----------
    args : LoaderArgs
        The parsed CLI arguments.
    """
    render_report(load_all(args.data_dir.resolve(), args.db.resolve()))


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
        default=RAW_DATA_FUND_DIR,
        help="Directory with the CSV files. Default: %(default)s",
    )
    parser.add_argument(
        "--db",
        type=Path,
        default=FUND_DB,
        help="DuckDB database file to create or update. Default: %(default)s",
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
    )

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
