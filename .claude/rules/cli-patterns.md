---
paths:
  - "**/cli.py"
  - "**/cli/**/*.py"
  - "**/errors.py"
  - "**/__main__.py"
  - "**/scripts/**/*.py"
  - "**/commands/**/*.py"
---

<!-- GENERATED FILE — DO NOT EDIT.
     Body:    .github/docs/prompts/rules/cli-patterns.md
     Scoping: the `globs:` field in that file
     Rebuild: make claude-rules

     `.claude/rules/` does not expand @path imports (ADR-0009), so this file
     carries a full copy of the rule body rather than a pointer to it.
-->

# CLI Output & the Error Boundary (Rich)

> **Status: ACCEPTED (Nov 30 2026 — D8).** Output decisions recorded the same day:
> **D9** — success is one green summary line on **stdout** (dbt-style, as in
> `load_market_seed.py`); no tables unless the command's job is to show data.
> **D10** — errors always on **stderr**; the coloured traceback only with `--traceback`.
> Codifies `learning_journey/foundations/src/learning_journey/` (`cli.py`, `errors.py`,
> `scripts/load_market_seed.py`), with the fixes from the Nov 30 review.
> The logging half (structlog, JSONL file, redaction) is `observability.md`.
>
> **Why Rich, and why this shape:** the tools people trust from the terminal print the
> same way: a quiet success line with counts and elapsed time (dbt's `Completed
> successfully` / `Done. PASS=…` on stdout); an error that names what failed, shows the
> facts in aligned lines, and ends with one `hint:` saying what to do next (uv, on
> stderr). A portfolio CLI that prints like that reads as production software in a
> 15-second demo GIF.
>
> Verified Nov 30 2026: Python 3.14, rich 15.0, structlog 26.1. All modules below pass
> `mypy --strict`, `ruff` (incl. `S`, `BLE`, `DTZ`) and the tests in `testing-and-eval.md`.

---

## 🧭 Five rules (the rest of this file implements them)

1. **stdout is for the result; stderr is for everything else.** The result is the green
   success line — or, with `--json`, one JSON object *instead of* it, so
   `load-seed --json | jq` always parses. Progress, warnings, errors, the `--traceback`
   panel and console logs go to stderr (clig.dev: primary and machine-readable output
   to stdout, messaging to stderr).
2. **Every command ends with exactly one line.** Success: `[succeeded] Loaded 4 tables
   into market.duckdb in 0.42s` — bold green, on stdout, with counts, the target and
   elapsed time. Failure: an `error[...]:` block on stderr. **No tables by default**:
   per-item detail (`table_loaded`) is a log event, shown with `-v`. Print a table only
   when showing data *is* the command's job (`list`, `report`).
3. **Errors are a fixed shape** (uv's): `error[code]: message` → aligned `key: value`
   facts → `hint:` (the next action) → `note:` (where the details are). No traceback for
   an expected error. The exit code comes from one table.
4. **Readable without colour.** uv's style guide: all CLI output must be understandable
   without colour, and `NO_COLOR` must be respected. Colour adds emphasis; the
   `[succeeded]`, `error`, `hint` words carry the meaning.
5. **Only the CLI layer prints or exits.** Library code logs and raises `AppError`; it never
   calls `print()`, `console.print()` or `sys.exit()`. `cli.run()` is the one place that
   turns an outcome into text and an exit code.

> **Exception — harness generators.** `scripts/build_*.py` and `check_hook_versions.py`
> are stdlib-only on purpose (they run from pre-commit before any `uv sync`). They keep
> `print(..., file=sys.stderr)` and exit 0/1; the Rich layer below does not apply to them.

---

## 📂 Layout

```
src/
├── cli.py                    # out/err consoles · build_parser · print_error · print_summary · run()
├── errors.py                 # ExitCode · AppError family
├── observability/
│   ├── logging_setup.py      # configure_logging() — observability.md
│   └── redaction.py          # scrub() / redact_pii — used by logs AND by cli.py
└── commands/ (or scripts/)   # one module per command: library functions + main()
```

```toml
# pyproject.toml — an installed command, not `python path/to/file.py`
[project.scripts]
load-seed = "src.commands.load_seed:main"
```

---

## 🧱 `errors.py` — exit codes and the error family

```python
# src/errors.py
"""Exit codes and the one exception family the CLI boundary prints without a traceback."""

from __future__ import annotations

from collections.abc import Mapping
from enum import IntEnum
from typing import ClassVar


class ExitCode(IntEnum):
    """sysexits.h numbers, so shells, cron and orchestrators can branch on them."""

    SUCCESS = 0
    FAILURE = 1  # unexpected crash
    USAGE = 2  # argparse already exits 2
    DATA_ERROR = 65  # EX_DATAERR: input broke a data contract
    NO_INPUT = 66  # EX_NOINPUT: input missing or unreadable
    TEMP_FAIL = 75  # EX_TEMPFAIL: try again later (lock held, API overloaded)
    CONFIG = 78  # EX_CONFIG: bad settings or environment
    INTERRUPTED = 130  # 128 + SIGINT


class AppError(Exception):
    """A failure the user can act on: one sentence, an optional hint, no traceback."""

    code: ClassVar[str] = "app-error"  # stable kebab-case id: searchable, alertable
    exit_code: ClassVar[ExitCode] = ExitCode.FAILURE

    def __init__(
        self, message: str, *, hint: str | None = None, details: Mapping[str, object] | None = None
    ) -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint
        self.details: dict[str, object] = dict(details or {})
        if hint:
            self.add_note(f"hint: {hint}")  # PEP 678: a raw traceback still shows it

    def log_fields(self) -> dict[str, object]:
        return {
            "error_code": self.code,
            "error_type": type(self).__name__,
            "error": self.message,
            "hint": self.hint,
            **self.details,
        }


class InputNotFoundError(AppError):
    code: ClassVar[str] = "input-not-found"
    exit_code: ClassVar[ExitCode] = ExitCode.NO_INPUT


class DataContractError(AppError):
    code: ClassVar[str] = "data-contract-violation"
    exit_code: ClassVar[ExitCode] = ExitCode.DATA_ERROR


class ResourceBusyError(AppError):
    code: ClassVar[str] = "resource-busy"
    exit_code: ClassVar[ExitCode] = ExitCode.TEMP_FAIL


class ConfigError(AppError):
    code: ClassVar[str] = "invalid-config"
    exit_code: ClassVar[ExitCode] = ExitCode.CONFIG
```

| Exit | Name | When | Example |
|---|---|---|---|
| 0 | `SUCCESS` | the command did its job | |
| 1 | `FAILURE` | unexpected crash (a bug) | `RuntimeError` reached `run()` |
| 2 | `USAGE` | bad arguments — argparse exits 2 itself | `--mode ful` |
| 65 | `DATA_ERROR` | input broke a data contract | `DataContractError` |
| 66 | `NO_INPUT` | input missing or unreadable | `InputNotFoundError` |
| 75 | `TEMP_FAIL` | try again later | `ResourceBusyError` (DuckDB lock, API overloaded) |
| 78 | `CONFIG` | bad settings or environment | `ConfigError` (`LOG_FORMAT=yaml`) |
| 130 | `INTERRUPTED` | Ctrl-C | `KeyboardInterrupt` |

The numbers are the BSD `sysexits.h` values, so `make`, cron, Airflow and CI can branch on
*why* a run failed (retry on 75, page a human on 1, fix the file on 65) without parsing
text. `code` is the stable, searchable id (`error_code` in the JSONL file); never reuse
one for a different meaning.

---

## 🖨️ `cli.py` — consoles, messages and the boundary

```python
# src/cli.py
"""CLI boundary: the only module that prints, picks exit codes or ends the process."""

from __future__ import annotations

import argparse
import time
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Final

import structlog
from rich.console import Console
from rich.text import Text

from src.errors import AppError, ExitCode
from src.observability.logging_setup import configure_logging
from src.observability.redaction import scrub, scrubbed_traceback

out: Final = Console()  # stdout: the result, and the one green success line
err: Final = Console(stderr=True)  # stderr: progress, warnings, errors AND console logs
log = structlog.stdlib.get_logger(__name__)


def build_parser(prog: str, description: str) -> argparse.ArgumentParser:
    # 3.14: color=True is already the default; suggest_on_error is False until 3.15.
    parser = argparse.ArgumentParser(prog=prog, description=description, suggest_on_error=True)
    parser.add_argument(
        "-v", "--verbose", action="count", default=0, help="-v shows INFO logs, -vv shows DEBUG"
    )
    parser.add_argument(
        "--log-file", type=Path, metavar="PATH", help="append JSON lines (DEBUG and up) to PATH"
    )
    parser.add_argument(
        "--traceback",
        action="store_true",
        help="on an unexpected error, also print the coloured traceback (stderr)",
    )
    return parser


def print_error(
    message: str,
    *,
    code: str | None = None,
    details: Mapping[str, object] | None = None,
    hint: str | None = None,
    note: str | None = None,
) -> None:
    """uv-style block on stderr. Text.assemble: user data is never parsed as markup."""
    err.print(
        Text.assemble((f"error[{code}]" if code else "error", "bold red"), ": ", scrub(message)),
        soft_wrap=True,
    )
    if details:
        width = max(map(len, details)) + 1
        for key, value in details.items():
            err.print(
                Text.assemble("  ", (f"{key}:".ljust(width), "dim"), " ", scrub(str(value))),
                soft_wrap=True,
            )
    for label, style, text in (("hint", "bold cyan", hint), ("note", "bold", note)):
        if text:
            err.print(Text.assemble((label, style), ": ", scrub(text)), soft_wrap=True)


def print_summary(message: str, *, started: float) -> None:
    """The one success line, on stdout, in green — dbt-style.

    `[succeeded] Loaded 4 tables into market.duckdb in 0.42s`. The text carries the
    meaning; green is emphasis (NO_COLOR or a pipe drops it).
    """
    elapsed = time.perf_counter() - started
    line = f"[succeeded] {scrub(message)} in {elapsed:.2f}s"
    out.print(Text(line, style="bold green"), soft_wrap=True)  # Text(): [..] is literal


def run(
    command: Callable[[], None],
    *,
    name: str,
    verbosity: int = 0,
    log_file: Path | None = None,
    show_traceback: bool = False,
) -> ExitCode:
    """Configure logging, bind run context, map every outcome to one exit code."""
    try:
        fmt = configure_logging(verbosity=verbosity, log_file=log_file, console=err)
    except AppError as exc:
        print_error(exc.message, code=exc.code, hint=exc.hint)
        return exc.exit_code
    out.quiet = err.quiet = fmt == "json"  # container: stderr is a pure JSON stream
    run_id = uuid.uuid7().hex  # full 32 hex: the first 12 are only the ms timestamp
    where = f"details in {log_file} (run_id={run_id})" if log_file else None
    with structlog.contextvars.bound_contextvars(run_id=run_id, command=name):
        try:
            command()
        except AppError as exc:  # expected: short block, no traceback
            log.error("command_failed", **exc.log_fields())
            print_error(exc.message, code=exc.code, details=exc.details, hint=exc.hint, note=where)
            return exc.exit_code
        except KeyboardInterrupt:
            log.warning("command_interrupted")
            err.print(Text.assemble(("aborted", "bold yellow"), ": interrupted by user"))
            return ExitCode.INTERRUPTED
        except Exception as exc:  # the ONE catch-all, at the boundary
            log.exception("command_crashed")  # file gets the structured traceback
            print_error(
                f"unexpected {type(exc).__name__}: {exc}",
                note=where,
                hint=None if show_traceback else "rerun with --traceback for details",
            )
            if show_traceback:  # coloured Rich traceback; messages scrubbed, no locals
                err.print(scrubbed_traceback(exc, width=err.width))
            return ExitCode.FAILURE
        log.info("command_succeeded")
        return ExitCode.SUCCESS
```

**How it works**

- **Two consoles, created once.** `out` writes stdout (the green line, `--json`); `err`
  writes stderr and is passed
  to `configure_logging(console=err)`, so console logs, `Progress` and messages share one
  Rich console — log lines print above a live bar instead of tearing it
  (`observability.md`).
- **`Text.assemble`, never markup f-strings, for anything that contains data.** A message
  like `bad value [bold red]x[/] in column` or a path with `[1]` in it would be parsed as
  style tags and silently changed. `Text` pieces are printed literally (tested).
- **`scrub()` on every string the helpers print.** Rich prints do not pass through
  structlog, so log redaction does not protect them. The same `scrub()` runs here.
- **`soft_wrap=True`** stops Rich inserting hard line breaks, so one message stays one line
  in CI logs and when copied.
- **JSON mode silences Rich** (`out.quiet = err.quiet = True`): in a container, stderr must
  be a pure JSON stream for the collector (tested).
- **`run_id = uuid.uuid7().hex` — the full 32 characters.** The first 12 hex digits of a
  UUIDv7 are its millisecond timestamp, so a `[:12]` slice collides for two runs in the
  same millisecond (and every id in one run looks alike — `01a22cb2…`).
- **The one catch-all.** `except Exception` appears only here. `log.exception` gives the
  JSONL file the structured traceback (no locals). Without `--traceback` the screen gets
  the `error:` line and a hint — nothing else. With it, `err` also prints Rich's coloured
  traceback panel, built by `scrubbed_traceback()`: messages and notes scrubbed, locals
  off. (`console.print_exception()` would print the exception message raw.)
- **`print_summary` builds a `Text`, not markup**, so the literal `[succeeded]` is not
  read as a style tag; `style="bold green"` colours the whole line.
- **`suggest_on_error=True`.** Python 3.14 added it (default `False`; 3.15 turns it on):
  `--mode ful` → `maybe you meant 'full'?`. `color=True` is already the 3.14 default, and
  argparse honours `NO_COLOR` / `FORCE_COLOR` itself.

### What it looks like

```text
$ load-seed data/seed                                  # green on a terminal
[succeeded] Loaded 2 tables (2,532 rows) in 0.42s

$ load-seed data/seed --json | jq -c .
{"status":"succeeded","tables":2,"rows":2532,"elapsed_s":0.42}

$ load-seed data/seed -v                               # detail is a log, on stderr
2026-11-30T14:02:11Z [info     ] table_loaded    [src.commands.load_seed] rows=2520 table=bars_daily …
2026-11-30T14:02:11Z [info     ] table_loaded    [src.commands.load_seed] rows=12 table=tickers …
[succeeded] Loaded 2 tables (2,532 rows) in 0.42s

$ load-seed data/missing
error[input-not-found]: no CSV files in data/missing
  looked_in: data/missing
hint: run `make seed` first
$ echo $?
66

$ load-seed data/seed --log-file logs/load.jsonl      # then, on a crash:
error: unexpected KeyError: 'ticker'
hint: rerun with --traceback for details
note: details in logs/load.jsonl (run_id=01a22cb6992677a7…)

$ load-seed data/seed --traceback                      # the same error line, then
╭───────────────── Traceback (most recent call last) ─────────────────╮
│ … coloured frames and source; messages scrubbed; no locals …        │
╰─────────────────────────────────────────────────────────────────────╯
KeyError: 'ticker'
```

---

## ⚙️ A command — library layer vs command layer

```python
# src/commands/load_seed.py
"""Example command: load CSV seed files, show progress, end with one green summary line."""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import structlog
from rich.progress import Progress

from src import cli
from src.errors import InputNotFoundError

log = structlog.stdlib.get_logger(__name__)


@dataclass(frozen=True, slots=True)
class TableLoad:
    table: str
    rows: int


# ---- library layer: logs and raises AppError; never prints, never exits -----------
def find_seed_files(data_dir: Path) -> list[Path]:
    files = sorted(data_dir.glob("*.csv"))
    if not files:
        raise InputNotFoundError(
            f"no CSV files in {data_dir}",
            hint="run `make seed` first",
            details={"looked_in": str(data_dir)},
        )
    return files


def load_table(path: Path) -> TableLoad:
    with path.open(encoding="utf-8") as fh:
        rows = sum(1 for _ in fh) - 1  # stand-in for the real DuckDB load
    log.info("table_loaded", table=path.stem, rows=rows)
    return TableLoad(path.stem, rows)


# ---- command layer: owns the screen ---------------------------------------------
def load_all(data_dir: Path) -> list[TableLoad]:
    files = find_seed_files(data_dir)
    loads: list[TableLoad] = []
    # SAME console as the log handler; no live display when nobody watches (pipe, CI).
    with Progress(console=cli.err, transient=True, disable=not cli.err.is_interactive) as bar:
        task = bar.add_task("loading", total=len(files))
        for path in files:
            loads.append(load_table(path))
            bar.advance(task)
    log.info("load_committed", tables=len(loads), rows=sum(t.rows for t in loads))
    return loads


def main(argv: list[str] | None = None) -> None:
    parser = cli.build_parser("load-seed", "Load the synthetic seed CSVs")
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("--json", action="store_true", help="print the summary as JSON")
    args = parser.parse_args(argv)
    started = time.perf_counter()

    def command() -> None:
        loads = load_all(args.data_dir)
        rows = sum(t.rows for t in loads)
        if args.json:  # the machine contract: one JSON object, nothing else on stdout
            elapsed_s = round(time.perf_counter() - started, 3)
            summary = {"status": "succeeded", "tables": len(loads), "rows": rows}
            cli.out.out(json.dumps(summary | {"elapsed_s": elapsed_s}))
            return
        plural = "" if len(loads) == 1 else "s"
        cli.print_summary(f"Loaded {len(loads)} table{plural} ({rows:,} rows)", started=started)

    raise SystemExit(
        cli.run(
            command,
            name="load-seed",
            verbosity=args.verbose,
            log_file=args.log_file,
            show_traceback=args.traceback,
        )
    )


if __name__ == "__main__":
    main()
```

- **Library functions** (`find_seed_files`, `load_table`) log events and raise `AppError`
  subclasses. They are importable from a notebook, a test or Streamlit unchanged.
- **The command layer** (`load_all`, `main`) owns the screen: progress and the one
  summary line.
- **Log *and* print, for different readers.** `table_loaded` / `load_committed` go to the
  JSONL file (and to the console with `-v`); the green `[succeeded] …` line goes to the
  person now.
- **`Progress(console=cli.err, transient=True, disable=not cli.err.is_interactive)`**:
  the bar disappears when done (`transient`), and is skipped entirely when nobody watches
  — in a pipe or CI a live display only adds blank lines and control codes.
- **`--json` replaces the green line, never adds to it.** `out.out(...)` writes the string
  as-is: no wrapping, no highlighting, no markup. Human output may change between
  versions; `--json` must not.
- **`main()` ends with `raise SystemExit(cli.run(...))`** — the only exit in the program.

---

## 🎨 Colour and terminal detection

Rich decides colour once, for messages *and* logs (the console log handler parses
structlog's ANSI with `Text.from_ansi`, then the same rules apply):

| Variable | Effect in Rich 15 |
|---|---|
| `NO_COLOR` (non-empty) | no colour; wins over `FORCE_COLOR` |
| `FORCE_COLOR` (non-empty) | colour even when not a terminal |
| `TTY_COMPATIBLE=1` / `0` | treat the output as a terminal / not a terminal |
| `TTY_INTERACTIVE=1` / `0` | allow / forbid animation (Progress, status spinners) |
| `COLUMNS` | width when it cannot be detected (CI) |

**CI:** Rich's docs recommend `TTY_COMPATIBLE=1` and `TTY_INTERACTIVE=0` for GitHub Actions
— colour in the log viewer, no animation frames. Set them in the workflow `env:` block
(`project-scaffold.md`). **Docker:** `ENV LOG_FORMAT=json`; Rich is then silent anyway.

---

## 🧪 Testing CLI output

Assert on what a user and a script see — streams, exit codes, text — not on Rich
internals. Full tests in `testing-and-eval.md` (§ CLI output contract). Minimum set:

- success → exactly one line on stdout, bold green, starting `[succeeded]`; stderr empty
  at default verbosity;
- expected error → right exit code, `error[code]:` + `hint:` on stderr, **empty stdout**,
  no traceback;
- crash without `--traceback` → no traceback on screen; with it → Rich's traceback panel
  on stderr, PII scrubbed;
- untrusted text with `[brackets]` prints literally;
- PII in an error message is masked on screen **and** in the JSONL file;
- crash → exit 1, structured traceback in the file **without locals**, `run_id` is 32 hex;
- `LOG_FORMAT=json` → every stderr line parses as JSON;
- `--json` → stdout parses as JSON;
- mistyped choice → exit 2 with `maybe you meant`.

Set `NO_COLOR=1` and a fixed console width in a fixture so assertions compare plain text.

---

## 🚫 Anti-patterns

```python
# ❌ print() / console.print() / sys.exit() in library code — only cli.py prints or exits
# ❌ out.print(f"[green]loaded[/] {table}") — markup f-string with data: brackets in the
#    data become style tags. Use Text.assemble(("loaded", "green"), " ", table)
# ❌ Rich prints that skip scrub() — they never pass through log redaction
# ❌ Progress, warnings or errors on stdout — breaks `| jq` and `> file`
# ❌ A results table after every run — one summary line; detail belongs in -v logs
# ❌ The green line AND --json on stdout together — --json replaces it
# ❌ err.print_exception() / rich.traceback.install() — prints the exception message raw;
#    use err.print(scrubbed_traceback(exc, width=err.width))
# ❌ A traceback on screen without --traceback — the error line and hint are enough
# ❌ A Progress on a NEW Console() — logs then tear the bar; use cli.err
# ❌ A live display when not interactive — pass disable=not cli.err.is_interactive
# ❌ except Exception outside cli.run() — swallows bugs; raise AppError for expected cases
# ❌ Exit codes invented per script (sys.exit(3)) — use ExitCode
# ❌ uuid7().hex[:12] — that is the timestamp, not an id
# ❌ A success path that prints nothing — always end with the green summary line
```

> **Typer / Click?** `argparse` stays the default (stdlib, zero dependencies; 3.14 added
> colour and suggestions). Typer is fine for a multi-command CLI — it renders help and
> errors with Rich — but adopt it with an ADR, and keep `cli.run()` as the boundary
> underneath it.
