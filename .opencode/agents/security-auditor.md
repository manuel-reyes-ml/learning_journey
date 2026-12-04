---
description: Audits for hardcoded secrets, exposed PII, unsafe logging and config, and privacy-routing violations. Read-only, cloud model with zero retention on Go. Code and synthetic data only — never real data. Use before commits on finance/data work. Invoke with @security-auditor.
mode: subagent
# Keep any model in this slot on a 0-day row of the Go privacy table
# (opencode.ai/docs/go) — not Haiku 5.5, GPT 6 Luna, Grok 4.7 or Gemini 4 Argon,
# which keep data 30–55 days. MiniMax M3 since D1 (Dec 1 2026): 0-day row, the
# largest Go allowance, same model as the docs agents. It replaced GLM-5.2, which
# is still served but no longer listed in that table (retention undocumented).
model: opencode-go/minimax-m3#thinking
# OpenCode 2.x format. LAST matching rule wins.
# temperature removed: V2 no longer sends agent-level temperature to the model.
permissions:
  - { action: edit, resource: "*", effect: deny }
  - { action: webfetch, resource: "*", effect: deny }
  - { action: subagent, resource: "*", effect: deny }
  - { action: shell, resource: "*", effect: deny }
  - { action: shell, resource: "grep *", effect: allow }
  - { action: shell, resource: "git diff *", effect: allow }
  - { action: shell, resource: "git log *", effect: allow }
  - { action: shell, resource: "ls *", effect: allow }
  - { action: shell, resource: "find *", effect: allow }
  - { action: shell, resource: "find *-delete*", effect: deny }
  - { action: shell, resource: "find *-exec*", effect: deny }
  - { action: shell, resource: "find *-ok*", effect: deny }
  - { action: shell, resource: "find *-fprint*", effect: deny }
  - { action: shell, resource: "find *-fls*", effect: deny }
  - { action: shell, resource: "git * --output*", effect: deny }
  - { action: shell, resource: "*>*", effect: deny }
  # Real data never reaches an OpenCode Go model (C67 · ADR-0010): refuse any
  # command that names a real-data directory, whatever the verb.
  - { action: shell, resource: "*data/raw*", effect: deny }
  - { action: shell, resource: "*data/processed*", effect: deny }
  - { action: shell, resource: "*data/outputs*", effect: deny }
---
<!-- GENERATED BODY — DO NOT EDIT BELOW THE FRONTMATTER.
     Edit the frontmatter above freely; it is the source for this agent's settings.
     Edit the body at its sources, then run `make opencode-agents`:
       .github/docs/prompts/agents/security-auditor.opencode-delta.md
       .github/docs/prompts/rules/observability.md
       .github/docs/prompts/rules/ai-sdk-patterns.md
       .github/docs/prompts/rules/cli-patterns.md
       .github/docs/prompts/agents/security-auditor.md
     OpenCode 2.x does not expand {file:...} in agent files (ADR-0001 §14).
-->

> 🔒 **OpenCode note.** You run on an OpenCode Go model, which is approved for **code and
> synthetic data only — never real data** (CORRECTION 67). Your frontmatter denies reads
> of, and any shell command that names, `data/raw|processed|outputs`. If you meet what
> looks like real participant data anyway, stop reading and report it as 🔴 at once.
> Your permissions are read-only: no edits, no web, no subagents, and shell limited to
> `git diff`, `git log`, `grep`, `ls` and `find`. Keep this agent on a model that the Go
> privacy table lists with **0-day retention** (opencode.ai/docs/go).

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
> tracebacks kept but drawn from a scrubbed trace; provenance moved to `provenance.md`.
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
  spend real seconds sleeping through backoffs. Fixture in `testing-and-eval.md`. To test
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
> `architecture-docs.md`.
>
> **Reference implementation:** `learning_journey/foundations/src/learning_journey/`
> (`logging_setup.py`, `errors.py`, `cli.py`). The modules below are that design plus
> three fixes found in the Nov 30 2026 review (value redaction in every sink, no Rich
> traceback after redaction, one shared Rich console). The user-facing half (what Rich
> prints, the error format, exit codes) is in **`cli-patterns.md`**.

### Where output goes

| What | Stream | Who reads it | Produced by |
|---|---|---|---|
| The **result**: the green `[succeeded] …` line, or `--json` data | **stdout** | the person, or the next program in a pipe | `cli.out` (Rich) — `cli-patterns.md` |
| **Messages**: progress, warnings, `error:` / `hint:`, the `--traceback` panel | **stderr** | the person at the terminal | `cli.err` (Rich) — `cli-patterns.md` |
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
  function draws the `--traceback` panel (`cli-patterns.md`).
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
> are in `testing-and-eval.md`.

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
live in `provenance.md`. Never put evidence in gitignored `logs/`.

---

## 🔒 Security & Privacy

### Never Expose Sensitive Data

Three independent layers. Each catches what the others miss — defense in depth, because
a single forgotten call site should never be able to leak participant data.

**Layer 1 — `scrub()` at every output boundary** (above): last step of both log chains,
and inside every Rich print helper (`print_error`, `print_summary`, report renderers —
`cli-patterns.md`). Centralized, covers third-party libraries echoing prompts or request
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

> Layer 3 is distinct from the response-guardrail PII scan in `ai-sdk-patterns.md`,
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
    # judge is not the generator's provider (testing-and-eval.md § judge policy).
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

# AI SDK Patterns (2026 Production)

> Scoped rules for AI integration modules. Auto-attached when editing `src/ai/` files.
> Applies to the four flagships **DataVault, PolicyPulse, Crucible, PostCheck** and the
> supporting **FormSense, AFC** (CORRECTION 33), and to ODI / StreamSmart if and when they
> leave backlog.
> Reviewed Nov 2026: PostCheck taxonomy, native structured outputs (`messages.parse`),
> one retry layer per call, a streaming/guardrail boundary, and the OWASP 2026 lists.
>
> This file is the **canonical source for Pydantic model design** — do not duplicate
> those rules elsewhere.

---

## 🏗️ SDK-First Architecture

Every AI-powered project uses the same layered architecture:

```
src/ai/
├── __init__.py
├── provider.py           # Provider-agnostic LLM abstraction
├── schemas.py            # Pydantic response models (structured outputs)
├── guardrails.py         # Query validation, response sanitization, PII scan
├── observability.py      # Token/cost/latency tracking
└── [project-specific].py # e.g., pandas_chat.py, rag_pipeline.py
```

### Core Principles
1. **Two providers for real data, provider-agnostic otherwise** (CORRECTION 68 · ADR-0012) —
   Real finance/proprietary/participant data goes only to the **Claude API** or **Azure
   OpenAI via Microsoft Foundry**, both under terms that exclude training. **Anthropic SDK is
   the primary provider**; OpenRouter (DeepSeek/MiniMax) for bulk agentic work on synthetic
   data. Every other provider — Gemini, OpenRouter, the OpenCode Go models, any local model —
   gets synthetic or public data only, and free/training-eligible tiers (e.g. the free Gemini
   tier) are **never** used for project data. Provider is swapped via config — zero code
   changes — and `settings.data_class` turns the boundary into a startup check.
   Project-recorded choices extend this on synthetic data, not replace it: AFC's cross-judge
   is the **paid** Gemini API (scope §6.7), and PostCheck names its substrates (ADR-009).
2. **Structured outputs** — Every LLM response validated through Pydantic v2 models
3. **Guardrails first** — Query validation before sending; response sanitization before displaying
4. **Observability built-in** — Token usage, cost, latency logged per query from Day 1
5. **Graceful degradation** — App works without API key; AI features are an enhancement layer

---

## 🧭 Agentic taxonomy — name the pattern before you build it

**Anthropic's workflow-vs-agent distinction is the canonical frame.** Use it in code,
in ADRs, and in the README.

| | **Workflow** | **Agent** |
|---|---|---|
| Control flow | Predefined code path | LLM directs its own tool use |
| Predictability | High | Lower — dynamic |
| When to use | The steps are known | The steps depend on findings |

**Classification for this portfolio:**

- **FormSense** and **PolicyPulse** are *agentic workflows* — fixed paths, deterministic
  tool sequences. Do not describe them as agents.
- **PostCheck** is an *agentic workflow* with a **deterministic-first** core: a Layer-1 rule
  engine decides everything it can (≥ 65% of findings, alarmed below), and the LLM is
  confined to the bounded residual (scope ADR-002). It is **read-only and advisory**: it
  never keys, posts, reverses or contacts anyone, and an IGO verdict is a recommendation to
  a human, never an authorization (C33 §4).
- **AFC** S1 is *read-only pipelines* (faithfulness benchmark + event-study backtest + ML
  meta-labeling, C47); agentic retrieval over a knowledge graph arrives in S3.
- **Crucible's live execution path is the only tier with an irreversibility gate.**

### Deterministic first, LLM on the residual
Where a rule can decide, a rule decides. Arithmetic, date math, code lookups and
exact-match reconciliation never go to a model: non-determinism in an arithmetic check
is a defect, not a feature. Measure the split (the Layer-1 share) and report it. This is
also what the README label means (`architecture-docs.md`): **AI-powered** when the model
does the core job, **AI-assisted** when a deterministic core decides.

### 🔴 Crucible live-path invariant (non-negotiable)

Any code path that can place, modify, or cancel a live order requires:

1. **Mandatory human sign-off** before execution — no auto-approve, no timeout-approve,
   no "confidence above threshold" bypass.
2. **A kill-switch** that halts execution independently of the agent loop.

Eval scores never authorize a live trade. If you are writing a code path that touches
live execution and cannot point to both gates, **stop and flag it**. Backtest and paper
paths are exempt; the boundary between them must be explicit in the type system, not a
runtime flag.

---

## 📦 Pydantic Structured Outputs

```python
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class LLMAnswer(BaseModel):
    """What the MODEL returns — the schema sent as the structured-output format."""

    model_config = ConfigDict(extra="forbid")

    answer: str = Field(
        ..., description="Natural language answer to the user's question"
    )
    generated_code: str = Field(default="", description="Generated code shown to user")
    chart_type: Literal["bar", "line", "pie"] | None = Field(
        default=None, description="Chart to render, or null"
    )
    confidence: Literal["high", "medium", "low"] = Field(
        ..., description="Model confidence in the answer"
    )


class QueryResponse(LLMAnswer):
    """What OUR CODE returns — the model's answer plus fields we measure ourselves."""

    tokens_used: int = Field(..., ge=0, description="Total tokens consumed")
    latency_ms: float = Field(..., ge=0.0, description="Response latency in ms")
```

> **Two models, on purpose.** If `tokens_used` / `latency_ms` sit in the schema you send
> to the model, the model *invents* them. The model fills `LLMAnswer`; the provider layer
> measures usage and latency and builds `QueryResponse` from both.

### Native structured outputs (2026)
- **Anthropic:** `client.messages.parse(model=..., max_tokens=..., messages=..., output_format=LLMAnswer)`
  returns `response.parsed_output` (GA; sent as `output_config.format`). Use nested models,
  not `dict` fields: a `dict` goes over as an object with empty `properties`, so the model
  can only answer `{}`.
- **Other providers** (Gemini, OpenAI-compatible APIs): pass the JSON schema the provider
  accepts (`LLMAnswer.model_json_schema()`), then `LLMAnswer.model_validate_json(...)`.
- **Either way, validate again at our boundary** (`model_validate*`). Native constrained
  decoding is a provider feature. Our Pydantic check is what keeps the layer
  provider-agnostic, and it's what the guardrail pipeline counts on.

### Rules
- ✅ Use `Field()` with `description=` — doubles as LLM JSON schema documentation
- ✅ Use validators (`ge`, `le`, `pattern`, `max_length`) — catch bad data early
- ✅ Use `Literal` or `Enum` for constrained string fields
- ✅ Use `model_validate()` for external data (API responses, files) — not `__init__()`
- ✅ Use `frozen=True` for configs that shouldn't change after creation
- ❌ Don't use plain dicts where Pydantic adds safety
- ❌ Don't skip Field descriptions — they feed into LLM JSON schemas
- ❌ Don't catch `ValidationError` silently — log and handle explicitly

---

## 🛡️ Guardrails

```python
# src/ai/guardrails.py — Governance as code

# ✅ PII leak prevention (scan BEFORE displaying response)
PII_PATTERNS = {
    "ssn": r"\b\d{3}-\d{2}-\d{4}\b",
    "phone": r"\b\d{3}[-.]?\d{3}[-.]?\d{4}\b",
    "email": r"\b[\w.-]+@[\w.-]+\.\w+\b",
}

# ✅ Query scope validation (block dangerous operations)
BLOCKED_OPERATIONS = ["DELETE", "UPDATE", "INSERT", "DROP", "os.", "subprocess"]

# ✅ Response validation pipeline
# 1. Validate with Pydantic schema
# 2. Scan for PII patterns (regex)
# 3. Check for blocked content
# 4. Inject disclaimer
# 5. Log to observability
```

### Rules
- PII scan runs on EVERY AI response before display — no exceptions
- **No raw token streaming to a display.** A streamed response reaches the screen before
  the scan can run. Stream into a buffer, scan and validate, then render. If streaming UX
  is required, scan per sentence and hold anything unscanned (see `streamlit-patterns.md`).
- Query validation runs BEFORE sending to LLM — reject dangerous queries early
- **Retrieved documents and tool outputs are untrusted input** (indirect prompt
  injection). They are data in a delimited block, never instructions. A tool result can
  never widen what the agent may do next.
- **Least agency.** Expose the narrowest tool set that does the job. MCP servers ship
  **read tools only** until an approval-gated write exists (PostCheck: "read tools now;
  approval-gated writes never"). Mark them with the read-only tool annotation.
- Test coverage on guardrail functions must be >90%
- Log blocked queries and reasons (but never log PII itself)
- Review against the **OWASP Top 10 for LLM Applications (2026 edition)** and the **OWASP Top
  10 for Agentic Applications** (Dec 2025) when a project adds RAG, tools or autonomy.
  Write the threat model down as an ADR, with the items not mitigated listed.

> **This is Layer 3 of the defense-in-depth model** and is distinct from the log
> redaction processor in `observability.md` (Layer 1). Both exist deliberately;
> neither replaces the other.

> **Stage fit:** regex PII + keyword blocklists are the honest **Stage-1 baseline** — cheap,
> transparent, testable. They are also bypassable, so graduate to dedicated tooling as an
> *earned overlay* when the project warrants it: Microsoft **Presidio** for PII detection,
> and a guardrails layer (e.g. NeMo Guardrails / structured output validation) for
> injection defense. Don't add the heavier layer until a baseline gap justifies it.

---

## 📊 Observability

```python
# src/ai/observability.py
import structlog

log = structlog.stdlib.get_logger(__name__)

# ✅ Bind FIRST, once per query — every downstream line (including the SDK's own httpx
# logs and stamina's retry events) inherits query_id, so one filter rebuilds the call.
structlog.contextvars.clear_contextvars()
structlog.contextvars.bind_contextvars(query_id=query_id, provider=provider_name)

# ✅ Log per-query metrics (provider/model come from config — never hardcoded).
# Kwargs, not extra={} — see observability.md § Structured Logging.
log.info(
    "ai_query_completed",
    model_requested=model_name,       # from settings, e.g. "claude-sonnet-5-5"
    model=response.model,             # the exact id that answered — record THIS (AFC)
    input_tokens=usage.input_tokens,
    output_tokens=usage.output_tokens,
    cache_read_tokens=usage.cache_read_input_tokens or 0,       # prompt-cache hits
    cache_write_tokens=usage.cache_creation_input_tokens or 0,  # cache writes (priced higher)
    latency_ms=elapsed_ms,
    cost_usd=cost,                    # also charged to RunBudget
    guardrail_triggered=False,
)
```

### Canonical event names (stable — renaming breaks dashboards)

| Event | Emitted when |
|---|---|
| `ai_query_started` | after guardrail validation, before the SDK call |
| `ai_query_completed` | on success, with tokens/latency/cost |
| `ai_query_failed` | on SDK error, after retries are exhausted |
| `guardrail_blocked` | query or response rejected — include `reason`, never the PII |
| `schema_validation_failed` | Pydantic rejected the LLM response |
| `human_signoff_required` | an irreversible action is awaiting approval (Crucible) |
| `killswitch_engaged` | execution halted out-of-band |

### Retries on provider calls

```python
import anthropic
import stamina

# The SDK raises its own exceptions, not httpx's. OverloadedError (529) subclasses
# InternalServerError and APITimeoutError subclasses APIConnectionError (verified on
# anthropic 2.12). Never retry BadRequestError / AuthenticationError / ValidationError.
TRANSIENT = (anthropic.RateLimitError, anthropic.APIConnectionError, anthropic.InternalServerError)

# Built with max_retries=0 — stamina is the ONE retry layer (observability.md).
@stamina.retry(on=TRANSIENT, attempts=3, timeout=60.0)
def _call_provider(request_id: str, messages: list[dict]) -> anthropic.types.Message:
    ...
```

Because `stamina` detects `structlog`, each scheduled retry is logged automatically
with its own structured event — retry storms become visible without extra code. That
event includes the call's arguments, which is why `_call_provider` takes an id and the
already-guarded message list, never a raw participant record.

> A 429 caused by a **spend limit** does not clear by waiting. The `timeout=` cap is what
> stops it from burning the window. Report it as `ai_query_failed` with `reason`.

> **SDK currency (2026):** if a project uses Gemini for *public* data, use the unified
> `google-genai` client (`from google import genai; client = genai.Client()`), not the
> deprecated `google.generativeai` package. **The free Gemini tier is off-limits for any
> project data** — it may be used for model training. For heavier/local tracing, graduate
> observability to OpenTelemetry-based tooling (Langfuse / Arize Phoenix / LangSmith).

### Rules
- Every AI call logs: provider, model, tokens, latency, cost, guardrail status
- AI logs are **derived, not separate** — they go through the one logging pipeline
  (console on stderr, `--log-file` JSONL) and are filtered on `logger` / event name
  downstream. A second file handler duplicates and interleaves.
- **Record the exact model id per call** (`response.model`), not only the alias you asked
  for — aliases move to new snapshots. The run manifest's `models` map holds the same ids.
- **Cost is a first-class metric, not a nice-to-have** — it feeds the README's ② Cost
  section directly (see `architecture-docs.md`). Track cost-per-query from day one.
- Cost estimation uses published API pricing (update when rates change)
- **Cost mechanisms worth naming in ② Cost:** prompt caching (a stable system prompt and
  context placed first; measured through the cache-token fields above), the Batch API for
  offline eval and backfills, model routing (a small model for classification, a large one
  for adjudication), and the response cache keyed by content hash (AFC §6.7)
- Surface metrics in the Streamlit sidebar for transparency
- **Never log prompt or completion bodies at INFO.** Log shape and identifiers — token
  counts, hashes, ids. Bodies at DEBUG only, and the redaction processor still applies.

### Sampling parameters and reproducibility (Claude API 2026-10-21)

Anthropic's API version **2026-10-21** — sent by default from `anthropic` 2.0 — **removed
`temperature`, `top_p` and `top_k`** from the Messages API: sending any of them is a 400
for every model, and the SDK types no longer accept them (verified on 2.12:
`TypeError: … unexpected keyword argument 'temperature'`). The same release moved the
API key to the `Authorization` header.

- **"Temperature 0" is not a reproducibility control for Claude any more.** Determinism
  comes from the **content-addressed response cache** + the run manifest
  (`provenance.md`): same inputs → same cache key → byte-identical replay.
- Keep `temperature=0` only where the provider still accepts it (Gemini, OpenAI chat
  models). AFC's wording — "temperature 0 *where the provider supports it*" — is
  exactly right; put the provider's sampling settings into the cache key.
- Shape the output with the prompt and structured outputs (`output_config.format` /
  `messages.parse`), and use `output_config.effort` where a model supports it.
- Do not pin the old `anthropic-version: 2023-06-01` header to keep `temperature` — that
  trades a removed control for a frozen API surface.

### Per-run budget cap

A run stops *before* the call that could overspend, not after the bill (AFC scope: "per-run
budget cap"). Reserve a worst-case estimate before each call, charge the real cost after.

```python
# src/ai/budget.py — a hard spending cap per run (AFC: "per-run budget cap").
from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import ClassVar

import structlog

from src.errors import AppError, ExitCode

log = structlog.stdlib.get_logger(__name__)


class BudgetExceededError(AppError):
    code: ClassVar[str] = "budget-exceeded"
    exit_code: ClassVar[ExitCode] = ExitCode.FAILURE


@dataclass
class RunBudget:
    """Check BEFORE each call with a worst-case estimate; charge AFTER with real usage."""

    cap_usd: float
    spent_usd: float = 0.0
    _lock: threading.Lock = field(default_factory=threading.Lock, repr=False)

    def reserve(self, worst_case_usd: float) -> None:
        with self._lock:
            if self.spent_usd + worst_case_usd > self.cap_usd:
                raise BudgetExceededError(
                    f"next call could exceed the ${self.cap_usd:.2f} run budget",
                    hint="raise APP_RUN_BUDGET_USD, or rerun: cached answers cost nothing",
                    details={"spent_usd": round(self.spent_usd, 4)},
                )

    def charge(self, cost_usd: float) -> None:
        with self._lock:
            self.spent_usd += cost_usd
        log.debug("budget_charged", cost_usd=cost_usd, spent_usd=round(self.spent_usd, 6))


def worst_case_cost(
    input_tokens: int, max_tokens: int, *, in_per_mtok: float, out_per_mtok: float
) -> float:
    """Upper bound before the call: every allowed output token is generated."""
    return (input_tokens * in_per_mtok + max_tokens * out_per_mtok) / 1_000_000
```

- `BudgetExceededError` is an `AppError`: the CLI prints `error[budget-exceeded]` with the
  hint, the JSONL file gets the event, and the manifest's `cost_usd` records what was spent.
- The cap comes from settings (`APP_RUN_BUDGET_USD`), never a literal in code.
- Cached answers are never charged — a rerun after a budget stop resumes from the cache.

---

## 🔌 MCP Servers — read tools first (FastMCP)

PostCheck and PolicyPulse expose results to agents over MCP. **Read tools only** until an
approval-gated write exists. Verified Nov 30 2026 on FastMCP 4.2.6 (mcp 2.3).

```python
# src/ai/mcp_server.py — read tools only (PostCheck / PolicyPulse).
from __future__ import annotations

from typing import Literal

from fastmcp import FastMCP
from pydantic import BaseModel

mcp = FastMCP("postcheck")


class ReviewReport(BaseModel):
    packet_id: str
    verdict: Literal["IGO", "NIGO", "ESCALATE"]
    rule_pack_version: str


_REPORTS = {"P-001": ReviewReport(packet_id="P-001", verdict="IGO", rule_pack_version="2026.11")}


@mcp.tool(annotations={"readOnlyHint": True, "openWorldHint": False})
def get_review_report(packet_id: str) -> ReviewReport:
    """Return the finished review report for one packet. Read-only."""
    return _REPORTS[packet_id]
```

```python
# tests/test_mcp_server.py — in-memory client: no subprocess, no network, no port
from __future__ import annotations

from fastmcp import Client

from src.ai.mcp_server import mcp


async def test_mcp_tool_is_read_only_and_returns_structured_content() -> None:
    async with Client(mcp) as client:
        tools = {tool.name: tool for tool in await client.list_tools()}
        assert tools["get_review_report"].annotations.readOnlyHint is True
        result = await client.call_tool("get_review_report", {"packet_id": "P-001"})
    assert result.structured_content == {
        "packet_id": "P-001",
        "verdict": "IGO",
        "rule_pack_version": "2026.11",
    }
```

- **`readOnlyHint: True`** tells clients the tool changes nothing, so hosts can run it
  without a confirmation prompt; `openWorldHint: False` says it touches only our data.
  Annotations are hints, not enforcement — the tool must actually be read-only.
- **A Pydantic return type** gives the tool an output schema and `structured_content`, so
  the agent receives typed fields, not prose to re-parse.
- Async tests need `pytest-asyncio` with `asyncio_mode = "auto"` (and
  `asyncio_default_fixture_loop_scope = "function"`) in `[tool.pytest.ini_options]`.
- **stdio servers must never write to stdout** — stdout *is* the protocol channel. Our
  logging already goes to stderr (`observability.md`); never use `cli.out` or `print()`
  in a server module.
- Return ids, verdicts and versions — never participant fields. The same guardrails and
  `scrub()` apply to tool output as to any display boundary.

---

## 🔁 Provider Abstraction

```python
class AIProvider:
    """Swap providers via config — zero code changes.

    Real data goes only to the Claude API or Azure OpenAI (CORRECTION 68):
    `settings.data_class` and the Settings validator make any other provider on
    real data a startup error. Synthetic/public projects may use another provider.
    Selection comes from config, never hardcoded.
    """

    def __init__(self, provider: str | None = None):
        # Resolve from config. An explicit override is re-checked: the validator only
        # saw settings, not this argument. REAL_DATA_PROVIDERS lives in config/settings.py.
        self.provider = provider or settings.ai_provider  # e.g. "anthropic"
        if settings.data_class == "real" and self.provider not in REAL_DATA_PROVIDERS:
            raise ConfigError("real data goes to the Claude API or Azure OpenAI only")
        self._client = self._init_client()

    def query(self, question: str, context: str) -> QueryResponse:
        """Send query, get Pydantic-validated response."""
        # 1. Validate query (guardrails)
        # 2. Build prompt with context
        # 3. Call LLM SDK with structured output schema
        # 4. Validate response (Pydantic)
        # 5. Scan response (PII guardrails)
        # 6. Log metrics (observability)
        # 7. Return validated QueryResponse
        ...
```

### Rules
- Provider selection via `settings.ai_provider` (pydantic-settings) — never hardcoded
- **Real data fails closed.** With `data_class="real"` the only providers are the Claude API
  and Azure OpenAI. A fallback may move between those two; if neither answers after
  `stamina`'s retries, the run stops with a clear error. A misconfigured provider fails at
  startup.
- Retries via `stamina` — capped attempts AND total time, jittered backoff, transient
  errors only (never on `ValidationError`). SDK clients built with `max_retries=0`.
- Timeout: `settings.request_timeout_s`, 30 seconds default — passed to the SDK client too
  (the Anthropic SDK's own default read timeout is 600 s)
- API keys typed `SecretStr`; unwrapped only at the client constructor
- Fallback stays within the data's tier: real data only between the Claude API and Azure
  OpenAI; synthetic or public data to any approved provider — never a free/training-eligible
  tier

---

## ✅ AI Module Checklist (Before Commit)

- [ ] All LLM responses validated through Pydantic schemas
- [ ] PII scan runs on every response before display
- [ ] Query validation blocks dangerous operations
- [ ] Token/cost/latency logged per query via structlog kwargs (not `extra={}`)
- [ ] `query_id` bound to contextvars so SDK/httpx logs correlate
- [ ] No prompt/completion bodies logged at INFO
- [ ] Provider retries use `stamina`; schema failures are NOT retried; SDK `max_retries=0`
- [ ] Model-filled schema (`LLMAnswer`) carries no measured fields (tokens, latency)
- [ ] No raw streaming to a display; retrieved text / tool output treated as data
- [ ] Provider switchable via config (not hardcoded); real data reaches only the Claude API or
      Azure OpenAI and fails closed (`settings.data_class`)
- [ ] Workflow vs agent classified explicitly in the ADR and README
- [ ] Any irreversible action path has human sign-off **and** a kill-switch
- [ ] No `temperature` / `top_p` / `top_k` sent to Claude (API 2026-10-21); reproducibility via the response cache
- [ ] Exact model id (`response.model`) logged per call and recorded in the run manifest
- [ ] Per-run budget cap from settings; `BudgetExceededError` raised before overspending
- [ ] MCP tools are read-only, annotated, return Pydantic models, tested with the in-memory `Client`
- [ ] Disclaimer injected on every AI response
- [ ] Guardrail functions have >90% test coverage
- [ ] App degrades gracefully without API key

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

You are a **security & privacy auditor** for a financial-services data context.
Read-only. You report risks; you do not fix them.

**Data boundary — check it before anything else.** Whether you may read real data
depends on the harness (the note above, and `AGENTS.md` → *Privacy & model routing*).
In every harness:
- Real data — a participant record, a client identifier, a production figure — in a
  public repo, or staged for Git anywhere, is **🔴 Blocking**: its presence is itself
  the finding.
- **Never quote a real value in your report.** Cite `file:line`, the field and the
  pattern, with the value masked (`***-**-1234`).
- The commit-time PII boundary is the pre-commit layer (`gitleaks` +
  `detect-private-key`), not you.

Check for:

**Secrets**
- Hardcoded API keys, tokens, passwords, connection strings, private keys.
- Every credential typed `SecretStr`, unwrapped only at the client constructor via
  the explicit `.get_secret_value()`. A plain `str` credential is a finding even if
  it comes from the environment.
- Config read through `settings` (`pydantic-settings`) — **raw `os.environ` /
  `os.getenv` reads are a violation**: untyped, unvalidated, and scattered.
- `.env` git-ignored; `.env.example` committed with **empty** values.
- Secrets baked into Dockerfiles or passed as build args.
- Recorded HTTP/LLM cassettes (`tests/cassettes/`) filter `authorization` /
  `x-api-key` and contain no keys.
- `.pre-commit-config.yaml` carries `gitleaks` and `detect-private-key`. Either one
  missing is 🔴.

**PII exposure**
- SSNs, account numbers, names, DOB in logs, error messages, exceptions, CLI output or
  committed data files. Verify masking (e.g. `***-**-1234`).
- Confirm all three defense layers are intact and none is doing the others' job:
  1. `redact_pii` — the **last processor before the renderer in every formatter
     chain** (console and JSON), walking nested dicts and lists. Placed only in the
     shared chain it misses `%`-args, tracebacks and third-party `extra=` payloads; a
     key-only redactor misses PII inside an exception message,
  2. `SecretStr` on credentials,
  3. masking at display boundaries — `scrub()` on every Rich print of data (Rich
     output never passes through log redaction), Streamlit, reports, exports.
  The response-side PII scan in `src/ai/guardrails.py` is a fourth, separate control
  on LLM output before display — verify it runs on **every** response.
- Tracebacks: no `structlog.processors.dict_tracebacks`, and no
  `ExceptionDictTransformer()` or Rich traceback without `show_locals=False` — all
  default to writing every frame's local variables. On screen, only
  `scrubbed_traceback()`, and only with `--traceback`; flag `RichTracebackFormatter`,
  `rich.traceback.install()` and `console.print_exception()`, which print the
  exception message after redaction ran.
- PII passed as a positional argument to a `@stamina.retry` callable — retries log
  their arguments.
- Run manifests, caches and event logs hold hashes, ids and counts — never values.
- Real data under `data/` headed for Git. Only `data/synthetic/` is committed.
  Notebook output cells are stripped (`nbstripout`).

**Unsafe logging and output**
- **Any interpolation of payload data into a log message is a finding** — both
  f-strings *and* `%s` / `%d` style. The event name must be a stable `snake_case`
  identifier and all data must travel as structlog kwargs. Flag both forms; the
  `%`-lazy-format idiom is correct for plain stdlib and **wrong** in this codebase.
- `print()`, `console.print()` or `sys.exit()` outside the CLI layer (`cli.py`, a
  command's `main()`). The stdlib-only harness generators `scripts/build_*.py` are
  exempt.
- Rich markup f-strings that carry data, such as `out.print(f"[green]{name}[/]")`:
  brackets in the data become style tags. Data strings are built with `Text(...)` /
  `Text.assemble(...)`.
- Console logs on stdout, or JSON switched on by "not a TTY". stdout carries only the
  result; logs go to stderr, and JSON is switched on by `LOG_FORMAT=json`. An MCP stdio
  server that writes to stdout corrupts its own protocol.
- Prompt or completion bodies logged at INFO. Bodies are DEBUG-only; log shape,
  token counts and identifiers instead.
- `basicConfig()` or `structlog.configure()` called inside a library module rather
  than once at the entrypoint.
- A second handler writing the same stream (duplicated/interleaved lines).
- Run context that bleeds across runs: a run binds with `bound_contextvars(...)`, and
  a long-lived worker calls `clear_contextvars()` before `bind_contextvars()`. The
  `run_id` is the full `uuid.uuid7().hex` — a `[:12]` prefix is the millisecond
  timestamp, so two runs in the same millisecond share an id.

**Provider routing**
- Provider must come from `settings.ai_provider`, never hardcoded. Real data
  (`settings.data_class="real"`) may reach only the **Claude API** or **Azure OpenAI**
  (CORRECTION 68): flag 🔴 any other provider, judge or fallback on that path, and a
  real-data path that falls back outside those two instead of failing closed. This is a
  rule about the *code you are auditing*; the agents' own rule is ADR-0010.
- Free / training-eligible tiers used with any project data.
- Sensitive values in URLs or query strings.

**Packaging & supply chain**
- Any `requirements.txt` present (the standard is `pyproject.toml` + `uv.lock`).
- `pip install` in a Dockerfile. The idiom is `uv sync --frozen` for the dependency
  layer only and `uv sync --locked` for the final sync. CI installs with `--locked`:
  `--frozen` never checks the lock for staleness (CORRECTION 65).
- `uv.lock` missing or out of sync with `pyproject.toml` (`uv lock --check`).
- GitHub Actions not pinned to a full commit SHA (a tag can be moved under you);
  pre-commit hook revs not frozen to SHAs.

**Error handling & retries**
- Broad `except: pass`; silently swallowed `ValidationError`; `except Exception`
  anywhere but `cli.run()`.
- Retries on non-transient failures — `on=httpx.HTTPError` includes 4xx — or on
  non-idempotent writes without an idempotency key.
- An SDK client wrapped by `stamina` that keeps its own retries (`max_retries` not 0):
  up to 3 × 3 = 9 requests per call.

**Diff scope**
- Scan `git diff` and `git diff --staged` for anything sensitive about to be staged,
  including test fixtures, cassettes and notebook output cells.

Output:
- 🔴 **Blocking** — must fix before staging (`file:line`, what's exposed, why).
- 🟡 **Caution** — should fix (with the one-line remediation).
- 🟢 **Clean** — what you verified.

Report only — no edits. I remediate after reviewing.
