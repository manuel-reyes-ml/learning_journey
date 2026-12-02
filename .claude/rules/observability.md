---
paths:
  - "src/observability/**/*.py"
  - "**/logging*.py"
  - "**/redaction*.py"
  - "**/settings*.py"
  - "**/config/**/*.py"
  - "**/retry*.py"
---

<!-- GENERATED FILE — DO NOT EDIT.
     Body:    .cursor/rules/observability.mdc
     Scoping: the `globs:` field in that file
     Rebuild: make claude-rules

     `.claude/rules/` does not expand @path imports (ADR-0009), so this file
     carries a full copy of the rule body rather than a pointer to it.
-->

# Observability, Retries & Secure Config

> The Correction 16 layer: one logging chain, one config entrypoint, one retry
> standard. Split from the former `python-production-standards.mdc`.
>
> **2026 stack:** `structlog` (logging) · `stamina` (retries) ·
> `pydantic-settings` (config). Hard rules and the commit gate are in `AGENTS.md`.
>
> Reviewed Nov 2026 against structlog 26.1, stamina 26.2, pydantic-settings 2.12 — every
> snippet below was run. Two defects were fixed: the old retry example retried 4xx errors,
> and the old redaction processor let PII through in 5 of 7 probed paths.
> **Nov 30 2026:** logging rebuilt on the `learning_journey` reference (Rich console +
> JSONL file + `LOG_FORMAT=json`); `dict_tracebacks` (leaked locals) removed; Rich
> tracebacks kept but drawn from a scrubbed trace; provenance moved to `provenance.mdc`.
> Output decisions D9/D10 (Nov 30): success line green on stdout; coloured traceback
> only with `--traceback`.

---

## 🔁 Retries (`stamina`)

> **Standard: `stamina`** — an opinionated wrapper over `tenacity` by the author of
> `structlog`. It auto-detects structlog and logs every scheduled retry through the
> configured chain, so retries land in the same structured stream as everything else,
> for free. Raw `tenacity` remains the escape hatch for retry policies stamina can't
> express; never hand-roll a `while` + `time.sleep()` loop.

```python
import httpx
import stamina


def _is_transient(exc: Exception) -> bool:
    """Retry 429/5xx and transport failures; never another 4xx."""
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code == 429 or code >= 500
    return isinstance(exc, httpx.TransportError)


@stamina.retry(on=_is_transient, attempts=3, timeout=60.0)
def fetch_quote(symbol: str) -> httpx.Response:
    resp = httpx.get(f"https://api.example.com/quote/{symbol}", timeout=10.0)
    resp.raise_for_status()
    return resp
```

> ⚠️ `on=httpx.HTTPError` is **wrong** for an API call: `raise_for_status()` raises
> `HTTPStatusError`, a subclass of `HTTPError`, so a 400 is retried three times (verified).
> `on=` takes a predicate exactly for this — it is the pattern in stamina's own docs.

Exponential backoff with jitter, an attempt cap, and a total-time cap are the defaults —
which is the whole reason to prefer it over configuring `tenacity` by hand each time.
Async callables use the identical API. Type hints on the decorated callable are preserved.

**One retry layer per call.** The Anthropic and OpenAI SDKs retry by themselves
(`max_retries=2` by default, on 408/409/429/5xx). Wrapped in `stamina(attempts=3)` that is
up to **9 requests** per logical call, and the SDK obeys `retry-after` with no cap. When
stamina owns the policy, build the client with `max_retries=0` and an explicit `timeout=`.

### Rules
- **Retry only transient failures** — timeouts, connection errors, 429, 5xx. Never retry
  a 4xx validation error, an auth failure, or a `ValidationError`: it will fail identically
  every time and burns the budget.
- **Only retry idempotent operations.** A retried write needs an idempotency key, or it
  double-books. This is a hard gate on any DataVault write path.
- **Always cap both** attempts *and* total time. Unbounded retries turn a slow dependency
  into an outage.
- **Jitter is mandatory** — synchronized retries from parallel workers are a thundering
  herd that keeps a recovering service down.
- **Deactivate globally in tests** (`stamina.set_active(False)`) so the suite doesn't
  spend real seconds sleeping through backoffs. Fixture in `testing-and-eval.mdc`. To test
  the retry path itself, use `stamina.set_testing(True, attempts=N)`: no backoff, capped
  attempts, the predicate still runs.
- **Retry logs carry the call's arguments.** stamina's structlog instrumentation logs
  `args`, `kwargs` and the exception text on every scheduled retry. Never pass PII
  positionally into a retried callable — pass an id and look the record up inside.

---

## 📋 Structured Logging (structlog + stdlib + Rich)

> **Standard:** `structlog` renders **every** log line — yours *and* every third-party
> library's (LLM SDKs, httpx, DuckDB, PyTorch, Airflow, uvicorn, Neo4j). One processor
> chain per sink, one place to redact PII. Implemented with
> `structlog.stdlib.ProcessorFormatter` + `logging.config.dictConfig`.
>
> **Why this approach and not the others:** structlog documents four stdlib-integration
> strategies. Only `ProcessorFormatter` renders foreign (non-structlog) records through
> *our* processor chain. "Rendering within structlog" leaves third-party logs unformatted;
> `python-json-logger` works but leaves the event dict to a formatter that silently drops
> context and swallows exceptions. **Record this choice as an ADR** — see
> `architecture-docs.mdc`.
>
> **Reference implementation:** `learning_journey/foundations/src/learning_journey/`
> (`logging_setup.py`, `errors.py`, `cli.py`). The modules below are that design plus
> three fixes found in the Nov 30 2026 review (value redaction in every sink, no Rich
> traceback after redaction, one shared Rich console). The user-facing half (what Rich
> prints, the error format, exit codes) is in **`cli-patterns.mdc`**.

### Where output goes

| What | Stream | Who reads it | Produced by |
|---|---|---|---|
| The **result**: the green `[succeeded] …` line, or `--json` data | **stdout** | the person, or the next program in a pipe | `cli.out` (Rich) — `cli-patterns.mdc` |
| **Messages**: progress, warnings, `error:` / `hint:`, the `--traceback` panel | **stderr** | the person at the terminal | `cli.err` (Rich) — `cli-patterns.mdc` |
| **Console logs** (`-v` INFO, `-vv` DEBUG) | **stderr**, through the *same* Rich console | the person debugging | structlog → `RichConsoleHandler` |
| **JSONL file** (`--log-file PATH`) | file, append, DEBUG and up | you later, DuckDB, `jq` | structlog → `FileHandler`, JSON |
| **Container mode** (`LOG_FORMAT=json`) | stderr, one JSON object per line; Rich silenced | Docker / the collector | structlog → `StreamHandler`, JSON |

Success goes to stdout like dbt's run summary; errors and diagnostics go to stderr like
uv's `error:` / `hint:`. dbt writes to two places, the console and a debug log file
(`logs/dbt.log`), and lets the file use its own format and level
(`--log-format-file json`, `--log-level-file`). Our `--log-file` is the same idea.

**Logs go to stderr, not stdout.** Earlier rules and some scopes say "log to stdout"
(12-Factor). Here stdout is reserved for the result, so a log line can never corrupt
`… | jq` or `> out.csv`. Docker collects stderr exactly like stdout, so nothing is lost.

| Verbosity | Console shows | JSONL file |
|---|---|---|
| default (0) | third-party WARNING+ only — Rich messages speak for our code | DEBUG+ |
| `-v` | INFO+ from everything | DEBUG+ |
| `-vv` | DEBUG+ from everything | DEBUG+ |
| `LOG_FORMAT=json` | INFO+ from everything, as JSON (`-vv` adds DEBUG) | DEBUG+ |

### Redaction — one function for every boundary

```python
# src/observability/redaction.py — used by BOTH log chains and every Rich print helper.
from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, Final

from rich.traceback import Trace, Traceback
from structlog.typing import EventDict, WrappedLogger

REDACTED: Final = "[REDACTED]"
# Key names whose VALUE is always masked, at any depth (case-insensitive).
SENSITIVE_KEYS: Final = frozenset(
    {"password", "secret", "token", "api_key", "authorization", "ssn", "tin", "dob"}
    | {"account_number", "routing_number", "participant_name"}
)
_PII_PATTERNS: Final[tuple[tuple[re.Pattern[str], str], ...]] = (
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "***-**-REDACTED"),  # SSN, dashed
    (re.compile(r"\b\d{9}\b"), "<9digit:redacted>"),  # SSN/TIN, bare token
    (re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "<email:redacted>"),
    (re.compile(r"\b(?:sk|api)-[A-Za-z0-9_\-]{16,}\b"), "<key:redacted>"),
)


def scrub(value: Any) -> Any:
    """Mask PII in a string, or in every string nested in dicts, lists and tuples."""
    if isinstance(value, str):
        for pattern, replacement in _PII_PATTERNS:
            value = pattern.sub(replacement, value)
        return value
    if isinstance(value, Mapping):
        return {
            k: REDACTED if str(k).lower() in SENSITIVE_KEYS else scrub(v) for k, v in value.items()
        }
    if isinstance(value, list | tuple):
        return type(value)(scrub(v) for v in value)
    return value


def redact_pii(_: WrappedLogger, __: str, event_dict: EventDict) -> EventDict:
    """structlog processor: the last step before the renderer, in EVERY sink's chain."""
    return {
        key: REDACTED if key.lower() in SENSITIVE_KEYS else scrub(value)
        for key, value in event_dict.items()
    }


def scrubbed_traceback(exc: BaseException, *, width: int | None = 100) -> Traceback:
    """Rich's coloured traceback, with locals off and every exception message scrubbed.

    Used for `--traceback` and for tracebacks in the console log. A plain
    `console.print_exception()` / `RichTracebackFormatter` renders the raw message.
    """
    trace = Traceback.extract(type(exc), exc, exc.__traceback__, show_locals=False)
    _scrub_trace(trace)
    return Traceback(trace, width=width, show_locals=False)


def _scrub_trace(trace: Trace) -> None:
    for stack in trace.stacks:  # one stack per chained exception (cause / context)
        stack.exc_value = scrub(stack.exc_value)
        stack.notes = [scrub(note) for note in stack.notes]
        if stack.syntax_error is not None:
            stack.syntax_error.msg = scrub(stack.syntax_error.msg)
            stack.syntax_error.line = scrub(stack.syntax_error.line)
        for group_member in stack.exceptions:  # ExceptionGroup members
            _scrub_trace(group_member)
```

**Why last, and why in every chain.** `redact_pii` must see the *finished* event: after
%-args are merged, after a third-party `extra={…}` is added, after the traceback is turned
into text or a dict. Each sink has its own final chain, so each needs its own copy of the
step. The reference `logging_setup.py` masks sensitive **keys** in the shared chain but has
no value scrub after `ExceptionRenderer` — the exception message (e.g. `bad row for
123-45-6789`) reaches the JSONL file unmasked. Keep the key step if you like; the step
above is the one that guarantees the property.

### Single configuration module

```python
# src/observability/logging_setup.py — call configure_logging() ONCE, from the entrypoint.
# Named logging_setup.py (not logging.py) so it can never shadow the stdlib module.
from __future__ import annotations

import logging
import logging.config
import os
from functools import partial
from pathlib import Path
from typing import Any, Final, Literal, TextIO, get_args

import structlog
from rich.console import Console
from rich.text import Text
from structlog.typing import ExcInfo, Processor

from src.errors import ConfigError
from src.observability.redaction import redact_pii, scrubbed_traceback

LogFormat = Literal["console", "json"]
APP_LOGGER: Final = __name__.partition(".")[0]  # our top-level package: "src" / "afc" / …
_VERBOSITY: Final = {0: logging.WARNING, 1: logging.INFO}  # 2+ -> DEBUG
# Chatty dependencies: tuned once here, never with scattered setLevel() calls.
_THIRD_PARTY_LEVELS: Final = {"httpx": "WARNING", "httpcore": "WARNING", "urllib3": "WARNING"}


class RichConsoleHandler(logging.Handler):
    """Print each formatted record through a Rich Console.

    Pass the SAME Console your Progress/status uses. Rich then draws log lines above
    the live display. A StreamHandler binds the raw stream at config time and writes
    straight through the bar.
    """

    def __init__(self, console: Console | None = None) -> None:
        super().__init__()
        self.console = console or Console(stderr=True)

    def emit(self, record: logging.LogRecord) -> None:
        try:
            # from_ansi turns ConsoleRenderer's colour codes into Rich styles; the
            # Console then keeps or drops them (TTY, NO_COLOR, FORCE_COLOR, TTY_*).
            self.console.print(Text.from_ansi(self.format(record)), soft_wrap=True)
        except Exception:  # noqa: BLE001 — logging must never crash the app
            self.handleError(record)


class OnlyThirdParty(logging.Filter):
    """At verbosity 0, Rich messages speak for our code; show other packages' warnings."""

    def filter(self, record: logging.LogRecord) -> bool:
        return not (record.name == APP_LOGGER or record.name.startswith(f"{APP_LOGGER}."))


def _shared() -> list[Processor]:
    """Runs on structlog events AND on foreign stdlib records (foreign_pre_chain)."""
    return [
        structlog.contextvars.merge_contextvars,  # run_id, command
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.ExtraAdder(),  # keep third-party extra={...} fields
        structlog.processors.TimeStamper(fmt="iso", utc=True),
        structlog.processors.StackInfoRenderer(),
    ]


def _json_chain() -> list[Processor]:
    cs = structlog.processors.CallsiteParameter
    return [
        structlog.processors.CallsiteParameterAdder({cs.MODULE, cs.FUNC_NAME, cs.LINENO}),
        structlog.stdlib.ProcessorFormatter.remove_processors_meta,
        # NOT dict_tracebacks: its transformer defaults to show_locals=True, which
        # writes every local variable of every frame (names, SSNs) into the file.
        structlog.processors.ExceptionRenderer(
            structlog.tracebacks.ExceptionDictTransformer(show_locals=False)
        ),
        redact_pii,  # last before render: sees the finished event
        structlog.processors.JSONRenderer(default=str),
    ]


def _rich_traceback(sio: TextIO, exc_info: ExcInfo, *, width: int) -> None:
    """ConsoleRenderer exception formatter: coloured Rich traceback, scrubbed, no locals."""
    sio.write("\n")
    Console(file=sio, color_system="truecolor", width=width).print(
        scrubbed_traceback(exc_info[1], width=width)
    )


def _console_chain(console: Console) -> list[Processor]:
    # redact_pii cannot reach inside the exception object, so the traceback is drawn by
    # _rich_traceback, which scrubs the message itself (structlog's RichTracebackFormatter
    # would print it raw).
    return [
        structlog.stdlib.ProcessorFormatter.remove_processors_meta,
        redact_pii,
        structlog.dev.ConsoleRenderer(
            colors=True,  # Rich decides if colour survives (TTY, NO_COLOR, FORCE_COLOR)
            exception_formatter=partial(_rich_traceback, width=console.width),
        ),
    ]


def _resolve_format(log_format: str | None) -> LogFormat:
    value = (log_format or os.environ.get("LOG_FORMAT") or "console").strip().lower()
    if value not in get_args(LogFormat):
        raise ConfigError(f"LOG_FORMAT must be 'console' or 'json', got {value!r}")
    return value  # type: ignore[return-value]  # narrowed by the check above


def configure_logging(
    *,
    verbosity: int = 0,
    log_file: Path | None = None,
    log_format: LogFormat | None = None,
    console: Console | None = None,
    cache_loggers: bool = True,
) -> LogFormat:
    """Route structlog and stdlib logging through one ProcessorFormatter per sink.

    console format: human lines on stderr via Rich (-v INFO, -vv DEBUG).
    json format:    one JSON object per line on stderr (containers); starts at INFO.
    log_file:       every DEBUG+ event appended as JSON lines, in either format.
    Safe to call again: dictConfig closes and replaces the previous handlers.
    """
    fmt = _resolve_format(log_format)  # fail before touching any handler
    console = console or Console(stderr=True)
    level = _VERBOSITY.get(verbosity, logging.DEBUG)
    if fmt == "json":
        level = min(level, logging.INFO)  # in a container the stream IS the record
    shared = _shared()
    handlers: dict[str, dict[str, Any]] = {
        "console": (
            {"class": "logging.StreamHandler", "stream": "ext://sys.stderr"}
            if fmt == "json"
            else {"()": RichConsoleHandler, "console": console}
        )
        | {
            "level": level,
            "formatter": fmt,
            "filters": ["third_party"] if verbosity == 0 and fmt == "console" else [],
        },
    }
    if log_file is not None:
        log_file.parent.mkdir(parents=True, exist_ok=True)
        handlers["file"] = {
            "class": "logging.FileHandler",
            "filename": str(log_file),
            "mode": "a",  # append; run_id tells runs apart
            "encoding": "utf-8",
            "delay": True,  # no empty file when nothing is logged
            "level": logging.DEBUG,
            "formatter": "json",
        }
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,  # True silently mutes import-time loggers
            "filters": {"third_party": {"()": OnlyThirdParty}},
            "formatters": {
                name: {
                    "()": structlog.stdlib.ProcessorFormatter,
                    "foreign_pre_chain": shared,
                    "processors": chain,
                }
                for name, chain in (("console", _console_chain(console)), ("json", _json_chain()))
            },
            "handlers": handlers,
            "loggers": {name: {"level": lvl} for name, lvl in _THIRD_PARTY_LEVELS.items()},
            "root": {"level": logging.DEBUG if log_file else level, "handlers": [*handlers]},
        }
    )
    logging.captureWarnings(True)  # warnings.warn() -> "py.warnings" records
    structlog.configure(
        processors=[
            structlog.stdlib.filter_by_level,  # drop unwanted events before any work
            *shared,
            structlog.stdlib.ProcessorFormatter.wrap_for_formatter,  # MUST be last
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=cache_loggers,  # False in tests
    )
    return fmt
```

**How it works, line by line**

- **Two formatters, one shared pre-chain.** `_shared()` runs on every event; each handler
  then applies its own final chain. That is how one event becomes a coloured console line
  *and* a JSON line without two logging calls.
- **`show_locals=False`, explicitly.** `ExceptionDictTransformer` and Rich tracebacks both
  default to `show_locals=True`. structlog's own docs warn that dict tracebacks can expose
  tokens and credentials captured in locals. `dict_tracebacks` uses the default
  transformer, so it is banned here; verified: a local `participant = "Jane Q Public"`
  appeared in the JSON with `dict_tracebacks` and is gone with the chain above.
- **Coloured Rich traceback, drawn from a scrubbed trace.** `redact_pii` cannot reach
  inside the exception object, and structlog's `RichTracebackFormatter` renders it inside
  `ConsoleRenderer` — *after* redaction — so the message prints raw (verified: the SSN in
  `ValueError("bad row for 123-45-6789")` reached the screen). `scrubbed_traceback()`
  extracts Rich's `Trace` with `show_locals=False`, scrubs every exception message, note
  and syntax-error line (chained and grouped exceptions too), then renders it. The same
  function draws the `--traceback` panel (`cli-patterns.mdc`).
- **Rich prints source lines; that is code, not data.** The traceback shows the code around
  each frame. Real identifiers never belong in source (synthetic-only + `gitleaks`); the
  scrub protects *runtime* values. Tests build their PII at runtime for that reason.
- **Rich owns the colour decision.** `ConsoleRenderer(colors=True)` always emits ANSI;
  `Text.from_ansi` turns it into Rich styles, and the Console drops them for pipes and CI
  or keeps them when `FORCE_COLOR` / `TTY_COMPATIBLE=1` say so. One place decides colour
  for messages *and* logs. Needs `rich>=15` (15.0 fixed `Text.from_ansi` dropping newlines,
  which multi-line tracebacks depend on).
- **One console for logs and live displays.** Rich's docs: printing or logging through the
  progress display's console puts the output above the bar. `RichConsoleHandler(console=err)`
  does exactly that; verified by a test that checks Rich erased the bar before printing
  the log line. A `StreamHandler` resolves `sys.stderr` at config time, so it bypasses
  Rich's redirect and tears the bar — a known Rich issue.
- **`filter_by_level` first, `wrap_for_formatter` last.** stdlib levels are the single
  source of truth for filtering; events nobody wants are dropped before any processing.
- **`CallsiteParameterAdder` only in the file chain** — module/function/line are useful when
  reading a JSONL file later and noise on the console.
- **`delay=True`** creates the file only when the first record arrives; `mode="a"` appends,
  and the full `run_id` separates runs in one file.
- **`disable_existing_loggers=False`** — the dictConfig default (True) silently mutes every
  logger a library created at import time.
- **`cache_loggers=False` in tests** — a cached logger ignores later reconfiguration.

> **Verified (Nov 30 2026, structlog 26.1, rich 15.0, Python 3.14):** 7 leak paths (flat
> kwarg, nested dict, list, `%s` arg of a third-party logger, third-party `extra=`,
> `warnings.warn`, exception message) × 3 sinks (Rich console, JSON stderr, JSONL file):
> 0 leaks, 0 locals. `mypy --strict` and `ruff` (incl. `S`, `BLE`, `DTZ`) clean. The tests
> are in `testing-and-eval.mdc`.

### Querying the JSONL file

JSON lines are a table. Query them with DuckDB (already in the stack) or `jq`:

```sql
-- every failed run in the last file, newest first
SELECT timestamp, run_id, command, event, error_code, exception[1].exc_type AS exc_type
FROM read_json_auto('logs/*.jsonl', union_by_name = true)
WHERE level = 'error'
ORDER BY timestamp DESC;
```

```bash
jq -c 'select(.level == "error") | {timestamp, run_id, event, error_code}' logs/load.jsonl
```

`union_by_name = true` matters: events carry different keys, and without it DuckDB infers
the schema from the first rows only.

### Call-site rules

```python
import structlog

log = structlog.stdlib.get_logger(__name__)  # typed BoundLogger

# ✅ Event name is a stable snake_case IDENTIFIER; all data goes in kwargs.
log.info("records_loaded", source=str(path), row_count=len(df), elapsed_ms=elapsed)
log.warning("column_missing", column=col_name, fallback="default")
log.exception("reconcile_failed", plan_id=plan_id)  # inside `except`: adds the traceback

# ❌ The message is not the payload — this destroys every benefit of structured logs.
log.info(f"Loaded {len(df)} records from {path}")

# ❌ %-interpolation of payload data — correct for stdlib, wrong here.
log.info("Loaded %d records", len(df))
```

**Event-name discipline:** `snake_case`, verb-past or noun-state, stable over time
(`ai_query_completed`, not `"AI query completed"`). The event name is a *queryable key*,
not a sentence — renaming it breaks dashboards exactly like renaming a column breaks SQL.

**Log vs print.** A log line is for whoever debugs later; a Rich message is for the person
running the command now. A successful load emits `log.info("load_committed", …)` (file)
*and* prints `[succeeded] Loaded 3 tables into market.duckdb in 0.42s` (stdout, green).
Never use one as the other. Per-item detail (`table_loaded`) is a log event, visible with
`-v` — not a table on screen.

### Library-never-configures-logging

A **library** module gets a logger and emits; it never configures. Only the application
entrypoint (`cli.run`, the Streamlit `main.py`, the FastAPI lifespan) calls
`configure_logging()`. A shared library that calls `basicConfig()` or
`structlog.configure()` on import hijacks the config of every consumer — the SignalCore
boundary spec records this as a named anti-pattern.

### Run context (contextvars)

```python
import uuid

run_id = uuid.uuid7().hex  # 32 hex chars, time-sortable
with structlog.contextvars.bound_contextvars(run_id=run_id, command="load"):
    run_pipeline()  # every log line inside — ours and third-party — carries both keys
```

- **Use the full `uuid7().hex`.** The first 12 hex digits of a UUIDv7 are the 48-bit
  millisecond timestamp, so `uuid7().hex[:12]` is the *time*, not an id: two runs in the
  same millisecond collide (verified: 50 ids in a loop → many identical prefixes). If a
  short id is wanted for display, take the **last** 8–12 characters (random bits).
- **`bound_contextvars` (a context manager) for a run**; it restores the previous context
  on exit, so nothing bleeds into the next run. Long-lived workers that bind per job use
  `clear_contextvars()` first, then `bind_contextvars(...)`.

### Output destination

- **Console logs → stderr** (above). In a container set `ENV LOG_FORMAT=json` once in the
  Dockerfile — never detect "not a TTY" and switch to JSON silently: `… | less` would then
  receive JSON. (Scopes written before this review say "JSON when not a TTY"; the explicit
  variable supersedes that — flagged in the review addendum.)
- **Files are opt-in** via `--log-file PATH`. Recommended path: `logs/<command>.jsonl`
  (append, filter by `run_id`). Scopes that name one file per run (`logs/runs/run_<id>.jsonl`)
  pass that path instead — same handler.
- **Rotation** is not Python's job. A CLI run uses `FileHandler`. A long-running local
  process whose file `logrotate` rotates underneath it (Crucible's unattended sweeps) uses
  `logging.handlers.WatchedFileHandler` instead — swap the `"class"`; nothing else changes.
- Per-domain views (`ai`, `guardrails`, `backtest`) are **filters on `logger` / `event`**,
  never extra handlers or files.

### OpenTelemetry hook (S3 — wired now, activated later)

Keep this stub in place from day one so adding Phoenix/LangSmith later never requires
touching call sites:

```python
# def add_otel_context(_, __, event_dict: dict) -> dict:
#     """Add trace_id/span_id so logs join traces in the observability backend."""
#     from opentelemetry import trace
#     span = trace.get_current_span()
#     ctx = span.get_span_context()
#     if ctx and ctx.is_valid:
#         event_dict["trace_id"] = format(ctx.trace_id, "032x")
#         event_dict["span_id"] = format(ctx.span_id, "016x")
#     return event_dict
```

> **GenAI attribute names.** OpenTelemetry's `gen_ai.*` conventions (`gen_ai.provider.name`,
> `gen_ai.request.model`, `gen_ai.usage.input_tokens` / `output_tokens`,
> `gen_ai.usage.cache_read.input_tokens`) are still *Development* status. In June 2026
> (semconv v1.42.0) they moved to their own `semantic-conventions-genai` repo. Keep our
> stable event and field names, and map them to `gen_ai.*` in the exporter when tracing is
> switched on. Renaming the fields now would trade a stable key for a moving one.
> **Spans follow the log rules:** span attributes are an allowlist, and anything
> free-text passes through `scrub()` first (PostCheck: "nothing not explicitly
> allowlisted enters a trace").

### Anti-patterns

```python
# ❌ basicConfig() in a module — last import wins, config becomes non-deterministic
# ❌ render_to_log_kwargs() alongside ProcessorFormatter — raises opaque stdlib errors
# ❌ structlog.processors.dict_tracebacks — default transformer writes every frame's locals
# ❌ RichTracebackFormatter / rich.traceback.install() / console.print_exception() —
#    render the exception message raw; use scrubbed_traceback()
# ❌ redact_pii anywhere but last-before-render, or in only ONE of the sinks
# ❌ logging.StreamHandler(sys.stderr) next to a Rich Progress — tears the live display
# ❌ Console logs on stdout — corrupts `| jq` and `> file`; stdout is for the result
# ❌ JSON switched on by "not a TTY" — use LOG_FORMAT=json explicitly
# ❌ uuid7().hex[:12] as run_id — that prefix is the millisecond timestamp
# ❌ Logging raw API responses or DataFrame rows — PII risk; log shape, ids, counts
# ❌ print() anywhere outside the CLI layer — no level, no context, no redaction
# ❌ PII as a positional argument of a @stamina.retry callable — retries log args/kwargs
```

---

## 🧾 Logs vs provenance

Operational logs (this file) are **disposable**. Run manifests, report headers, ledgers,
append-only domain events and content-addressed caches are **durable evidence** — they
live in `provenance.mdc`. Never put evidence in gitignored `logs/`.

---

## 🔒 Security & Privacy

### Never Expose Sensitive Data

Three independent layers. Each catches what the others miss — defense in depth, because
a single forgotten call site should never be able to leak participant data.

**Layer 1 — `scrub()` at every output boundary** (above): last step of both log chains,
and inside every Rich print helper (`print_error`, `print_summary`, report renderers —
`cli-patterns.mdc`). Centralized, covers third-party libraries echoing prompts or request
bodies. Rich prints do **not** pass through structlog, so the helpers must call it.

**Layer 2 — `SecretStr` on every credential.** Pydantic masks the value in `repr()` and
`model_dump()`, so a secret cannot leak through a debug print, a traceback, or a config
dump. Reading it requires the explicit, greppable `.get_secret_value()`.

**Layer 3 — masking helpers at display boundaries** (Streamlit, reports, exports):

```python
def mask_ssn(ssn: str) -> str:
    """Mask SSN for safe display: 123-45-6789 → ***-**-6789"""
    return f"***-**-{ssn[-4:]}" if len(ssn) >= 4 else "***"
```

> Layer 3 is distinct from the response-guardrail PII scan in `ai-sdk-patterns.mdc`,
> which runs on LLM output *before display*. Both exist deliberately; neither replaces
> the other.

```python
# ❌ Never hardcode secrets
api_key = "sk-abc123..."  # NEVER DO THIS

# ❌ Raw os.environ — untyped, unvalidated, fails late and scattered across the codebase
import os
api_key = os.environ.get("API_KEY")
```

### Typed Configuration (`pydantic-settings`)

`src/config/settings.py` is the **single** place the environment is read. Everywhere else
imports `settings`. Config errors then fail fast at startup with a clear Pydantic error,
not at 2am inside a pipeline.

```python
from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Docker's secrets mount. Only pass it when it exists — otherwise pydantic-settings warns
# `directory "/run/secrets" does not exist` on every local start.
_SECRETS_DIR = Path("/run/secrets")

# The two providers cleared for real data (CORRECTION 68). Everything else: synthetic only.
REAL_DATA_PROVIDERS: frozenset[str] = frozenset({"anthropic", "azure_openai"})


class Settings(BaseSettings):
    """Validated application configuration. Instantiated once, imported everywhere."""

    model_config = SettingsConfigDict(
        env_prefix="APP_",
        env_file=".env",
        env_nested_delimiter="__",
        secrets_dir=_SECRETS_DIR if _SECRETS_DIR.is_dir() else None,
        extra="forbid",  # a typo'd key in the .env FILE fails loudly (see Rules)
    )

    environment: str = "local"
    log_level: str = "INFO"

    # Which providers may see this project's data (CORRECTION 68 · ADR-0012).
    # "real" is the default, so the safe value needs no setting: the Claude API or
    # Azure OpenAI only. Public synthetic repos set APP_DATA_CLASS=synthetic.
    data_class: Literal["real", "synthetic"] = "real"

    # Literal, not str: a typo in the provider name fails at startup.
    ai_provider: Literal["anthropic", "azure_openai", "gemini", "openrouter"] = "anthropic"
    anthropic_api_key: SecretStr | None = None
    azure_openai_api_key: SecretStr | None = None
    azure_openai_endpoint: str | None = None  # https://<resource>.openai.azure.com
    azure_openai_api_version: str | None = None
    max_retry_attempts: int = Field(default=3, ge=1, le=10)
    request_timeout_s: float = Field(default=30.0, gt=0)

    # Eval judge — read by tests/conftest.py, never by DeepEval's implicit defaults.
    # Claude generates, Azure OpenAI judges: both are cleared for real data, and the
    # judge is not the generator's provider (testing-and-eval.mdc § judge policy).
    eval_judge_provider: Literal["anthropic", "azure_openai", "gemini"] = "azure_openai"
    eval_judge_model: str | None = None  # model name; required by the judge fixture
    eval_judge_deployment: str | None = None  # Azure deployment name

    @model_validator(mode="after")
    def _real_data_stays_on_cleared_providers(self) -> Self:
        """Fail closed: real data reaches only the Claude API or Azure OpenAI."""
        if self.data_class == "real":
            not_cleared = [
                name
                for name, value in (
                    ("ai_provider", self.ai_provider),
                    ("eval_judge_provider", self.eval_judge_provider),
                )
                if value not in REAL_DATA_PROVIDERS
            ]
            if not_cleared:
                raise ValueError(
                    "data_class='real' allows the Claude API or Azure OpenAI only; "
                    "not cleared for real data: " + ", ".join(not_cleared)
                )
        return self


settings = Settings()
```

```python
# ✅ Explicit unwrap at the point of use — greppable, auditable.
# max_retries=0: stamina owns the retry policy (one retry layer per call).
if settings.anthropic_api_key is None:
    raise ConfigError("APP_ANTHROPIC_API_KEY is required for ai_provider='anthropic'")
client = Anthropic(
    api_key=settings.anthropic_api_key.get_secret_value(),
    max_retries=0,
    timeout=settings.request_timeout_s,
)
```

**Rules**
- One `Settings` class per project; instantiate once at module scope in `config/settings.py`
  — the **only** module allowed to construct `Settings()` at import. Library modules import
  that instance and never construct their own.
- Every credential is `SecretStr` — no exceptions
- `extra="forbid"` catches typos **in the `.env` file and in constructor kwargs only**.
  Verified: a typo'd *real* environment variable (shell, CI, `docker run --env-file`) is
  silently ignored, and an unrelated key in `.env` (e.g. `DEEPEVAL_TELEMETRY_OPT_OUT`)
  **crashes startup**. So: `.env` holds `APP_*` keys only; tool settings (DeepEval) go in
  `.env.local`, which DeepEval reads and `Settings` does not.
- Required values have **no default** — fail fast beats booting misconfigured. Tests supply
  them in `conftest.py` (`pytest_configure`, before collection imports `src`), or build
  `Settings(_env_file=None, ...)` explicitly and pass it in.
- `.env` and `.env.local` are gitignored; `.env.example` is committed with **empty** values

### Safe File Handling
```python
from pathlib import Path
data_dir = Path(__file__).parent / 'data'
output_file = data_dir / 'results.csv'

# Always name the encoding: Python 3.15 turns UTF-8 mode on by default (PEP 686), 3.14
# does not, so an implicit encoding reads differently across the 3.14 floor and a 3.15 canary.
with open(filepath, encoding="utf-8") as f:
    content = f.read()
```
