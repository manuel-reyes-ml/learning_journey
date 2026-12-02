Run and interpret the test suite.

All context you need has already been injected above this text by
`.github/scripts/test_context.sh`.

**Do not attempt to load any of it yourself.** This body contains no `!` blocks and no
`@` references by design: command-template substitution is single-pass, so either would
arrive as literal text and silently never run (ADR-0003, `command-context-loading`).

**Check the context first.** If a block above is missing, empty, or shows a line
beginning `CONTEXT_ERROR`, **STOP and report which one**. Do not infer, reconstruct, or
reason from the rules files in place of the missing output.

The `PYTEST RUN` block is the pytest output. Interpret it — do not re-run it.

For any failure:
- Show the test name and file path
- Show the assertion error / short traceback
- Suggest a likely fix in one sentence
- If a Polars frame comparison differs **only in row order**, say so: Polars 2 runs lazy
  plans on the streaming engine and no longer guarantees `group_by` / join order. The fix
  is an explicit sort, not a looser assertion.
- If pytest rejects `--cov` as an unknown argument, the cause is a missing `pytest-cov`
  dev dependency, not a test failure; `--record-mode` unknown means `pytest-recording` is
  missing.
- `CannotOverwriteExistingCassetteException` means the code made a request no cassette
  holds (CI runs `--record-mode=none`). The fix is `make record` locally with synthetic
  inputs — never switching CI to a live API.
- `Coverage failure: total of N is less than fail-under=80` is a gate failure, not noise.
- A `TypeError: … unexpected keyword argument 'temperature'` from the Anthropic SDK is
  API 2026-10-21 (SDK 2.x removed sampling parameters) — remove the argument.

Also flag, without fixing (use the `CONFTEST FIXTURES PRESENT` block — do not guess):
- Missing `_reset_structlog` fixture in `conftest.py` (a cached bound logger makes log
  assertions test stale config)
- Missing `_no_retry_sleeps` fixture (`stamina.set_active(False)`) — the suite is
  spending real seconds sleeping through backoffs
- Any real participant data or secrets in fixtures — synthetic only
- A PII-in-logs test that uses `capture_logs()` **without** `processors=[redact_pii]`:
  `capture_logs` disables every configured processor, so it either fails or proves nothing.
  Note it if no end-to-end rendered-output test exists beside it.
- No end-to-end sink test (console + `LOG_FORMAT=json` + `--log-file`) asserting no PII
  and no traceback `locals`; no CLI contract test (exit codes, stdout/stderr split)
- A `vcr_config` that does not filter `authorization` / `x-api-key` or does not match on
  `body` — say which

If all pass, report the count and any coverage summary shown.
Do **NOT** modify any test or source files — report only.
