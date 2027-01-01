"""Provide the human-facing side of every CLI: Rich output, shared flags, error boundary.

Two audiences, two channels. Every message has exactly one owner:

* **Rich** speaks to the person at the terminal: a summary table, or
  ``error:`` / ``hint:`` lines. Short, readable, no internals.
* **structlog** writes the record: every event with its fields and the run_id,
  plus the full traceback when something crashes. It is kept on disk only
  with ``--log-file``.

Attributes
----------
out : rich.console.Console
    Console bound to stdout, for the command's result.
err : rich.console.Console
    Console bound to stderr, for errors, hints and notices.

See Also
--------
learning_journey.errors : The exceptions `run` turns into messages.
learning_journey.logging_setup : Where the log records go.

Notes
-----
Streams follow the Command Line Interface Guidelines (clig.dev): the command's
result goes to stdout, so it can be piped or redirected. Errors, hints and logs
go to stderr, so they never pollute that result.

With ``LOG_FORMAT=json`` (containers) nobody reads the terminal: a log collector
captures stdout and stderr and parses each line. `run` then silences both `out`
and `err`, so the only output is JSON log lines on stderr. Nothing is lost: the
``load_committed`` and ``command_failed`` events already hold what the summary
table and the ``error:`` / ``hint:`` lines would have shown.
"""

from __future__ import annotations

import argparse
import uuid  # uuid is a stdlib module that makes UUIDs: 128-bit IDs designed to be unique.
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Final

import structlog
from rich.console import Console
from rich.rule import Rule
from rich.text import Text

from learning_journey.errors import AppError, ExitCode
from learning_journey.logging_setup import configure_logging, get_logger, scrub, scrubbed_traceback

__all__ = [
    "add_observability_args",
    "err",
    "out",
    "print_error",
    "run",
    "section",
]


out: Final[Console] = Console()
err: Final[Console] = Console(stderr=True)

log = get_logger(__name__)


def _log_note(log_file: Path | None, run_id: str) -> str:
    """Build the ``note:`` line that points the user to the log record.

    Parameters
    ----------
    log_file : Path or None
        The ``--log-file`` path, or None if the run keeps no log file.
    run_id : str
        The id bound to every log event of this run.

    Returns
    -------
    str
        Where to find the details, or how to keep them next time.
    """
    if log_file is not None:
        return f"Details in {log_file} (run_id={run_id})"
    return f"Rerun with --log-file PATH to keep a structured record (run_id={run_id})."


def add_observability_args(parser: argparse.ArgumentParser) -> None:
    """Add the flags every script shares: ``-v``, ``--log-file`` and ``--traceback``.

    Parameters
    ----------
    parser : argparse.ArgumentParser
        The script's parser. The flags are added in place, under an
        "output and logging" group in ``--help``.

    See Also
    --------
    learning_journey.logging_setup.configure_logging : Consumes these flags.
    """
    group = parser.add_argument_group("output and logging")
    group.add_argument(
        "-v",
        "--verbose",
        action="count",
        default=0,
        help="Show log events on stderr: -v for INFO, -vv for DEBUG.",
    )
    group.add_argument(
        "--log-file",
        type=Path,
        metavar="PATH",
        help="Also write structured JSON logs (DEBUG and up) to PATH, appending.",
    )
    group.add_argument(
        "--traceback",
        action="store_true",
        help="On an unexpected error, also print the full traceback.",
    )


def section(title: str, *, console: Console = out) -> None:
    """Print a blank line, then ``==== title ====`` across the full terminal width."""
    console.print()

    # Adapts to the window: the width is read when each header prints,
    # never hardcoded like "=" * 70.
    console.print(Rule(Text(title, style="bold gray"), characters="=", style="dim"))


# The rule is: accept the most general type you need, and return the most
# specific one. For annotating parameters, it is preferred to use abstract
# collection types such as Mapping.
#   1. The function promises not to change your data. Mapping is read-only
#   to the type checker. Writing details["x"] = 1 inside the function failed
#   with Unsupported target for indexed assignment.
#   2. Why object instead of Any: object means “any value, but check its type
#   before you use it”. Any turns type checking off for that value.
def print_error(
    message: str,
    *,
    code: str | None = None,
    details: Mapping[str, object] | None = None,  # accept anything dict-like, read-only
    hint: str | None = None,
    note: str | None = None,
) -> None:
    """Print an error to stderr in the style uv and pip use.

    Parameters
    ----------
    message : str
        One sentence saying what went wrong.
    code : str or None, optional
        Stable error id shown as ``error[code]``. Default is None (plain ``error``).
    details : Mapping[str, object] or None, optional
        Context printed as indented, aligned ``key: value`` lines. Default is None.
    hint : str or None, optional
        What to do next, printed after a ``hint:`` label. Default is None.
    note : str or None, optional
        Extra information, printed after a ``note:`` label. Default is None.

    Notes
    -----
    The lines are built from `rich.text.Text` pieces rather than Rich markup
    strings. Messages often contain square brackets (lists, paths) that Rich
    would otherwise read as style tags and swallow.

    ``soft_wrap=True`` stops Rich from inserting hard line breaks, so each line
    stays a single line in CI logs and when copied.

    Examples
    --------
    >>> print_error(
    ...     "bars_daily.csv does not match its column contract",
    ...     code="data-contract-violation",
    ...     details={"expected": "ticker, session_date", "found": "ticker, date"},
    ...     hint="Regenerate the seed files, then rerun this loader.",
    ... )  # doctest: +SKIP
    error[data-contract-violation]: bars_daily.csv does not match its column contract
      expected: ticker, session_date
      found:    ticker, date
    hint: Regenerate the seed files, then rerun this loader.
    """
    section("Errors and Warnings", console=err)
    label = f"error[{code}]" if code else "[error]"
    err.print(Text.assemble((f"{label} >> ", "bold red"), (scrub(message), "red")), soft_wrap=True)
    if details:
        width = max(len(key) for key in details) + 1
        for key, value in details.items():
            err.print(
                Text.assemble(" ", (f"{key}:".ljust(width), "dim"), " ", scrub(str(value))),
                soft_wrap=True,
            )
    if hint:
        err.print(Text.assemble(" ", ("HINT >> ", "bold cyan"), scrub(hint)), soft_wrap=True)
    if note:
        err.print(Text.assemble(" ", ("NOTE >> ", "bold"), scrub(note)), soft_wrap=True)


def run(
    command: Callable[[], None],  # expects a function that takes no arguments
    *,
    name: str,
    verbosity: int,
    log_file: Path | None,
    show_traceback: bool,
) -> ExitCode:
    """Configure logging, then run a command inside the error boundary.

    This is the one place that turns exceptions into exit codes and messages,
    including configuration errors found while setting up logging. The command
    itself only raises; it never prints errors or calls ``sys.exit()``.

    Parameters
    ----------
    command : Callable[[], None]
        The work to do, with its arguments already bound (for example with
        `functools.partial`).
    name : str
        Command name, bound to every log event as ``command``.
    verbosity : int
        Number of ``-v`` flags, passed to `configure_logging`.
    log_file : Path or None
        The ``--log-file`` path, passed to `configure_logging` and used to tell
        the user where details are.
    show_traceback : bool
        On an unexpected error, also print a Rich traceback to stderr.

    Returns
    -------
    ExitCode
        `ExitCode.SUCCESS`; the error's own ``exit_code`` for an `AppError`
        (`ExitCode.CONFIG` for a bad ``LOG_FORMAT``); `ExitCode.INTERRUPTED` on
        Ctrl-C; `ExitCode.FAILURE` for anything else.

    See Also
    --------
    learning_journey.errors.AppError : Base class of the expected errors.
    learning_journey.logging_setup.configure_logging : The setup step run first.

    Notes
    -----
    Setup runs inside this function, not before it, so a configuration error
    gets the same ``error:`` / ``hint:`` treatment as any other expected error.
    It is printed but not logged: logging is not configured yet, and an
    unconfigured structlog would print a raw line to stdout.

    In JSON mode `out` and `err` are silenced for the run, so the process
    writes only JSON log lines. Both are reset at the start of every call, so
    one JSON run cannot silence a later console run in the same process (as in
    tests).

    A random ``run_id`` is bound to the logging context for the whole run, so
    every event (ours and third-party) carries it. The user sees the same id
    in the ``note:`` line, which leads from the terminal to the matching lines
    in the log file.

    * Expected errors are logged at ERROR level without a traceback: their
      fields already describe the problem.
    * Unexpected errors are logged with ``log.exception``, which records the
      full traceback in the log file.
    """
    out.quiet = err.quiet = False  # reset: a config error must always be visible

    try:
        log_format = configure_logging(verbosity=verbosity, log_file=log_file)
    except AppError as exc:
        print_error(exc.message, code=exc.code, details=exc.details, hint=exc.hint)
        return exc.exit_code

    out.quiet = err.quiet = log_format == "json"  # machines read stderr now: JSON lines only

    # - uuid4() is the random kind. 122 of its 128 bits come from the operating
    #   system's secure random number generator.
    #   Python 3.14 adds uuid.uuid7(), which is random but also sorts by time.
    # - .hex is the same ID as 32 hex characters without the dashes:
    #   52df94f0-c597-4877-… becomes 52df94f0c5974877…
    # - Keep all 32 characters. In a UUIDv7 the FIRST 48 bits (12 hex characters)
    #   are the Unix time in milliseconds, so a [:12] slice is a timestamp, not an
    #   ID: two runs in the same millisecond would share it. (The random part of a
    #   uuid7 is at the end; the "first 12 are random" rule was true for uuid4.)
    run_id = uuid.uuid7().hex
    with structlog.contextvars.bound_contextvars(run_id=run_id, command=name):
        log.debug("command_started")
        try:
            command()
        except AppError as exc:
            log.error("command_failed", exit_code=int(exc.exit_code), **exc.log_fields())
            print_error(
                exc.message,
                code=exc.code,
                details=exc.details,
                hint=exc.hint,
                note=_log_note(log_file, run_id),
            )
            return exc.exit_code
        except KeyboardInterrupt:
            log.warning("command_interrupted")
            err.print(Text.assemble(("aborted", "bold yellow"), ": interrupted by user."))
            return ExitCode.INTERRUPTED
        except Exception as exc:  # the boundary: a bug must never escape as a raw crash
            log.exception("command_crashed", error_type=type(exc).__name__, error=str(exc))
            print_error(
                f"Unexpected {type(exc).__name__}: {exc}",
                hint=None
                if show_traceback
                else "This looks like a bug, not a data problem. "
                "Rerun with --traceback to see where it failed.",
                note=_log_note(log_file, run_id),
            )
            if show_traceback:
                # Coloured Rich traceback, built from a scrubbed trace: print_exception()
                # would print the exception message raw. Locals are never printed.
                section("Traceback", console=err)
                err.print(scrubbed_traceback(exc, width=err.width))
            return ExitCode.FAILURE

        log.info("command_succeeded")
        return ExitCode.SUCCESS
