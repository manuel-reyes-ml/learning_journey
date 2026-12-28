Review the current working state for production readiness. Report only.

All context you need has already been injected above this text by
`.github/scripts/review_context.sh`.

**Do not attempt to load any of it yourself.** This body contains no `!` blocks and no
`@` references by design: command-template substitution is single-pass, so either would
arrive as literal text and silently never run (ADR-0003, `command-context-loading`).

Path-scoped rules don't load in this context — Read the .github/docs/prompts/rules/*.md whose
`paths:` match the changed files first.

**Check the context first.** If a block above is missing, empty, or shows a line
beginning `CONTEXT_ERROR`, **STOP and report which one**. Do not infer, reconstruct, or
reason from the rules files in place of the missing output.

The context blocks give you `RUFF CHECK`, `RUFF FORMAT CHECK`, `MYPY`, `PYTEST`,
`UV.LOCK IN SYNC`, `CHANGED FILES`, and the full source of every changed or new `.py`
file. Report from those blocks only.

**If the changed-files source block reports `CONTEXT_ERROR`, STOP.** A
production-readiness verdict with no source in context is a fabrication, and this
command's output is used to decide what ships.

Then statically verify across the `.py` sources provided:

**Code**
- `from __future__ import annotations` is the first line after the docstring
- All public functions have NumPy-style docstrings; full type hints (PEP 604 `X | None`)
- Pydantic validates external/LLM data; layer-boundary rule respected
- No `print()`, `console.print()` or `sys.exit()` outside the CLI layer (`cli.py`, a
  command's `main()`); library code logs and raises an `AppError` subclass instead

**Logging (structlog — NOT the stdlib idiom)**
- Log calls use **structlog kwargs**: `log.info("records_loaded", path=..., rows=...)`
- **No f-strings AND no `%s`/`%d` interpolation of payload data.** The `%`-lazy-format
  idiom is correct for plain stdlib logging and **wrong here** — flag both forms.
- Event names are stable `snake_case` identifiers, not sentences
- `configure_logging()` called once at the entrypoint; no `basicConfig()` or
  `structlog.configure()` inside a library module
- Run context via `bound_contextvars(...)` (a `with` block), or `clear_contextvars()`
  before `bind_contextvars()` in long-lived workers (no cross-run bleed)
- `run_id` is the full `uuid.uuid7().hex` — flag `uuid7().hex[:12]` or any prefix slice
  (the first 12 hex digits are the millisecond timestamp)
- No prompt/completion bodies logged at INFO
- If the logging module is in the sources: `redact_pii` is the **last processor before the
  renderer in EVERY formatter chain** (console and JSON) and walks nested values. Only in
  the shared chain, it leaks `%`-args, tracebacks and `extra=` payloads; a key-only
  redactor misses PII inside an exception message
- No `structlog.processors.dict_tracebacks` and no `ExceptionDictTransformer()` /
  `RichTracebackFormatter()` without `show_locals=False` — both default to writing every
  frame's local variables
- Tracebacks on screen come from `scrubbed_traceback()` only — flag
  `RichTracebackFormatter`, `rich.traceback.install()` and `console.print_exception()`:
  each prints the exception message after redaction ran
- Console logs go to **stderr**; a `StreamHandler(sys.stdout)` or logs on stdout is a finding.
  JSON output is switched on by `LOG_FORMAT=json`, not by "not a TTY"
- A `Progress` / `status` must use the same Rich console as the log handler (`cli.err`),
  with `disable=not console.is_interactive`

**CLI output (Rich) — see `cli-patterns.md`**
- stdout (`cli.out`) carries the result only: the green `[succeeded] …` line, or `--json`
  instead of it. Progress, warnings, errors, logs and the traceback go to stderr (`cli.err`)
- The coloured traceback prints only when `--traceback` is passed; otherwise the screen
  shows the `error:` line and a hint
- Strings containing data are built with `Text(...)` / `Text.assemble(...)` — flag Rich
  markup f-strings such as `out.print(f"[green]{name}[/]")` (brackets in data become tags)
- Every Rich print of data passes through `scrub()` — Rich prints bypass log redaction
- Expected failures raise an `AppError` subclass with a stable kebab-case `code` and an
  `ExitCode`; no ad-hoc `sys.exit(<int>)`; `except Exception` only in `cli.run()`
- A success path ends with one bold-green summary line (counts, target, elapsed time);
  flag a results table printed by default — per-item detail belongs in `-v` logs

**Provenance (when the change produces a published number)**
- A run manifest is written atomically (`runs/<run_id>/manifest.json`) with git SHA,
  `git_dirty`, lock hash, config/input/prompt hashes, exact model ids, seeds, counts, cost
- The manifest holds hashes, ids and counts only — never values
- Report headers carry agent / rule-pack / prompt / SOP versions (PostCheck)

**Config & secrets**
- All config through `settings` (pydantic-settings) — no raw `os.environ` / `os.getenv`
- Every credential typed `SecretStr`, unwrapped only at the client constructor
- No hardcoded secrets/API keys, no PII in logs, no real participant data in fixtures

**Reliability**
- Retries via `stamina` with capped attempts *and* total time, transient errors only
- No retry on `ValidationError` or auth failure; retried writes carry an idempotency key
- `on=httpx.HTTPError` (or any base class that includes `HTTPStatusError`) retries 4xx —
  flag it; the fix is a predicate that admits only 429/5xx/transport errors
- SDK clients wrapped by `stamina` are built with `max_retries=0` and an explicit timeout
  (otherwise 3 × 3 = 9 requests per call)
- No `temperature` / `top_p` / `top_k` passed to the Anthropic SDK — API 2026-10-21 removed
  them (`TypeError` in SDK 2.x, 400 on the wire); the exact `response.model` is logged
- LLM runs that can spend money have a `RunBudget` cap from settings

**Data & AI boundaries**
- Money is integer cents — flag `float` amounts and float arithmetic on money
- Polars reads that claim a contract use `schema=`; `schema_overrides=` silently ignores a
  missing column
- No model-filled schema contains measured fields (`tokens_used`, `latency_ms`)
- No raw `st.write_stream` / streamed model output reaching a display unscanned
- Tests that use cassettes: `vcr_config` filters `authorization` / `x-api-key` and matches
  on `body` (otherwise a changed prompt replays a stale answer)
- MCP server tools: `readOnlyHint` annotation, Pydantic return type, no stdout writes
- Eval suites: `HallucinationMetric` threshold matches the installed DeepEval direction
  (≥ 4.3: a *minimum*, so 0.85 / 0.90); the judge is built explicitly — no reliance on
  DeepEval's default and no `DEEPEVAL_MODEL`

**Packaging**
- `pyproject.toml` + committed `uv.lock`; no `requirements.txt`; no `pip install` in Dockerfile
- `UV.LOCK IN SYNC` must come from `uv lock --check` or `uv sync --locked`. A result from
  `uv sync --frozen` proves nothing about staleness (CORRECTION 65), so report it as
  **unverified**

Every finding must cite `file:line` from a source block you were given. A finding you
cannot cite is not a finding — omit it.

Summarize as:
- Passing checks
- Failing checks with `file:line`
- Suggested fix (one line each)

Do **NOT** fix anything — I decide what to address.
