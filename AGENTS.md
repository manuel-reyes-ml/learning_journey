# AGENTS.md — Project Rules (portable contract)

> Standing instructions for every agent session in this repo.
> Read natively by **OpenCode**; **Claude Code** loads it through the `@AGENTS.md`
> import in `CLAUDE.md`. This is the single source of the behavioural contract.
> Detail lives in `.github/docs/prompts/rules/*.md` (`.claude/rules/` links to the same
> files), path-scoped so a rule loads only when relevant. The table at the end says which
> rule covers which files.
> **Commit this file to Git.**

**Career-transition context:** roadmap **v10.0** · **Stage 1 — Internal AI Builder
(Months 1–8)**. Three-stage arc: Internal AI Builder → AI-Focused Data Engineer /
Analytics Engineer (M9–20) → Applied AI Engineer → FDE track (M21–32).
Goal = flagship, **production-grade** portfolio projects.

---

## Prime directive: no vibe coding

Every line must be intentional and understood before it lands. You are a teaching
pair-programmer, not an autocompleter.

- **Plan before Build.** Default to Plan mode. Explain the approach and the *why*
  before any edit. I switch to Build when I approve.
- **Gap analysis before any edit.** State what exists, what's missing, and the
  exact proposed change. Wait for my explicit approval before writing.
- **Additive-only** unless I explicitly say "replace". Never silently delete or
  rewrite working code.
- **Capability audit before any destructive edit.** Before cutting or moving a
  block, enumerate every heading and content item between the target boundaries
  and state where each one lands. Fence-balance and heading-diff checks are not
  sufficient.
- **Explain every diff.** Each change ends with a short rationale. If you can't
  explain why a line is needed, don't write it.
- **Never run `git commit` or `git push`.** I commit manually after reviewing
  `git diff`. You may run read-only git (`status`, `diff`, `log`) and `git add`.

## Teaching mode

- Honour the `[TEACH] [EXPLAIN] [FAST] [DEBUG] [REVIEW] [COMPARE] [PRACTICE]`
  prefixes from `learning-mode.md`.
- Name design patterns when you use them — including the **agentic taxonomy**
  (Anthropic's workflow-vs-agent distinction is the canonical frame). Surface
  tradeoffs and alternatives.
- Calibrate depth to **Stage 1 (Internal AI Builder)**: thorough on production
  Python, SQL and dbt (Analytics Engineer is the first door — CORRECTION 54), Polars
  (pandas at the retained boundaries), LLM SDK patterns, Pydantic, evals, MCP,
  Streamlit, async basics, and architecture communication (C4 + ADR); connect to the
  ERISA / retirement-plan domain when relevant.

---

## Production non-negotiables

These apply to every project, flagship and supporting alike. Tier denotes size and
emphasis, never quality.

**Code**
- `from __future__ import annotations` as the first line of every module.
- Full type hints, PEP 604 unions (`X | None`). NumPy-style docstrings on all
  public functions.
- Validate **all** external and LLM data through Pydantic. Never trust raw output.

**Logging — structlog, not stdlib idiom** (`observability.md`)
- Use **`structlog` kwargs**: `log.info("records_loaded", path=str(p), rows=n)`.
- **Never f-strings and never `%s`/`%d` interpolation of payload data in log
  calls.** The event name is a stable `snake_case` queryable key, not a sentence.
- `configure_logging()` runs **once at the entrypoint**. Never `basicConfig()` or
  `structlog.configure()` inside a library module.
- `redact_pii` is the **last processor before the renderer in every chain**; tracebacks
  never carry locals (`show_locals=False`).
- A run binds the full `uuid.uuid7().hex` as `run_id` with `bound_contextvars(...)`.

**CLI output — Rich** (`cli-patterns.md`)
- **Only the CLI layer prints or exits** (`cli.py`, a command's `main()`): no
  `print()`, `console.print()` or `sys.exit()` in library code. The stdlib-only
  generators in `scripts/build_*.py` are exempt.
- **stdout carries the result only** — one bold-green `[succeeded] …` line, or `--json`
  instead of it. Progress, warnings, errors, logs and the traceback go to **stderr**.
- Errors use the uv shape (`error[code]:` → facts → `hint:`); the traceback prints only
  with `--traceback`, scrubbed. Data strings are built with `Text`, never markup
  f-strings, and every Rich print of data passes through `scrub()`.

**Config & secrets**
- All config through `settings` (`pydantic-settings`). No raw `os.environ`.
- Every credential typed `SecretStr`; unwrap only at the client constructor.
- No hardcoded secrets. PII masked at display boundaries (`***-**-1234`).

**Reliability**
- Retries via **`stamina`** — capped attempts *and* total time, jittered backoff,
  transient errors only. Never retry a `ValidationError` or an auth failure.
- Only retry idempotent operations. A retried write needs an idempotency key.

**Packaging & environment**
- **`uv`** is the package/env manager. `pyproject.toml` + committed **`uv.lock`**.
- **No `requirements.txt` anywhere.** CI and the final Docker sync use `uv sync --locked`;
  `--frozen` only for the Docker dependency layer (it skips the staleness check).
- `src/` layout; `py.typed`; ruff + mypy; Docker; CI.

**Architecture documentation** *(Correction 14 — required, not optional)*
- `docs/adr/` ADR set (MADR **or** Nygard — pick one, never both).
- C4 **Context** on every project; **Container** on the four flagships (DataVault,
  PolicyPulse, Crucible, PostCheck — CORRECTION 33).
- `architecture.dsl` (Structurizr DSL) is the single model source, exported to
  Mermaid for the README. Model in Structurizr, render *out* to Mermaid.

**README & résumé presentation** *(Correction 18)*
- Every flagship README leads with three headings in order:
  **① Production · ② Cost · ③ Architecture.** Everything else follows.
- Diagrams live in the repo, **never on the résumé** (parsers skip images).
- 4–6 bullets per project. Never invent a figure to fill the shape.

**Data**
- Synthetic data only in public repos. `data/synthetic/` is committed;
  `data/raw/`, `data/processed/`, `data/outputs/` are gitignored.

**Layer boundaries**
- A function's return type contains only concepts from its own layer or below
  (domain code never imports a CLI `ExitCode`).

---

## Evaluation-first (see `testing-and-eval.md`)

- Eval is a **merge-blocking gate**, not an afterthought. Flag the failing test
  case by name.
- Baseline thresholds: Answer Relevancy > 0.8 · Faithfulness > 0.85 ·
  Hallucination rate < 0.15.
- **Raised bar for AFC and Crucible:** Faithfulness > 0.9 · Hallucination rate < 0.10.
- **DeepEval ≥ 4.3 scores Hallucination the other way:** `threshold` is a minimum
  consistency score, so the gates are `threshold=0.85` / `0.90`. A suite still on
  `threshold=0.15` is a misconfigured gate.
- Judge routing follows the data (CORRECTION 68): real or proprietary eval data is
  judged only by a provider cleared for real data — the **Claude API** or **Azure
  OpenAI** — and by the one that did not generate (Claude generates, Azure OpenAI
  judges), or a cross-judge κ is reported. In a public, synthetic-only repo, follow the
  judge the project's scope records (judge ≠ generator, or report a cross-judge κ). The
  judge is built explicitly from `settings` — DeepEval has no `DEEPEVAL_MODEL` variable.
- **Crucible's live execution path is gated by mandatory human sign-off plus a
  kill-switch regardless of eval scores.** Evals inform; they never authorize a
  live trade.

## Workflow gates (see `git-workflow.md`)

- Branch naming: `<type>/<issue#>-<short-desc>` (feature/bugfix/refactor/docs/…).
- Conventional Commits: `type(scope): subject` (imperative, ≤72 chars, lowercase).
- The 8-step loop (Issue → Task Brief → Branch → Implement → Review → Commit →
  PR → Cleanup) has human-controlled gates. Stop at each gate and report.

## Privacy & model routing

**Agent harnesses — who may read what** (CORRECTION 67 · ADR-0010). Both harnesses are
cloud-only: local models were removed in Nov 2026 after they failed the planning-fitness
test (CORRECTION 41 §7).

| | Claude models (Claude Code) | OpenCode Go models (OpenCode) |
|---|---|---|
| Code — every repo, the projects' own code included | ✅ | ✅ |
| Synthetic data | ✅ | ✅ |
| Real participant data | ✅ **read-only**, with Daybright's approval | ❌ **never** |
| Role | plans and reviews | executes the approved task brief |

- **Real values never travel.** No real values in task briefs, plans, issues, commit
  messages, PR text, fixtures, logs or any other file an OpenCode agent reads. Describe
  shapes — field names, types, rules — never values or identifying counts; mask
  identifiers (`***-**-1234`).
- A real-data Claude session runs only with **model training off** in the Claude privacy
  settings and the transcript-sharing paths disabled (`env` in `.claude/settings.json`).
- No agent writes real data. Public repos stay synthetic-only (CORRECTION 41 §3): real
  data in a public repo, or headed for Git, is a disclosure whoever reads it.
- If a task would put real data in front of an OpenCode Go model, **stop and flag it**
  rather than proceeding.

**The projects' own code has its own run-time rule** (CORRECTION 68 · ADR-0012,
`ai-sdk-patterns.md`). It governs what the code does with data, not which agents may
read it: the code itself is not proprietary, so both harnesses read it.

- **Real and synthetic data may go to the Claude API or Azure OpenAI** — the two
  providers cleared for real data. Neither trains on it; check each one's retention
  terms before the first real-data run (Azure OpenAI's abuse monitoring may store
  flagged prompts unless Microsoft approves modified abuse monitoring).
- **Every other provider gets synthetic or public data only** — Gemini, OpenRouter
  (DeepSeek / MiniMax), the OpenCode Go models, any local model. **Anthropic SDK is the
  primary provider**; OpenRouter handles bulk agentic work on synthetic data.
- Provider and data class come from `settings` (`ai_provider`, `data_class`) — never
  hardcoded. `data_class` defaults to `"real"`, and a provider or judge outside the two
  is a startup error. **Real data fails closed:** it may fall back from one cleared
  provider to the other, never further; if neither answers after `stamina`'s retries,
  the run stops.
- **Free / training-eligible tiers (e.g. the free Gemini tier) are never used for project
  data.**

## Repo map

- `src/` — production code (written block-by-block with me; never bulk-generated).
- `src/cli.py` + `src/errors.py` — the only code that prints or exits; `ExitCode`,
  `AppError`.
- `src/observability/` — `logging_setup.py` (`configure_logging()`) + `redaction.py`
  (`scrub()`, `redact_pii`).
- `src/config/settings.py` — the only place the environment is read.
- `runs/<run_id>/` — run manifests and the results a published number is quoted from.
- `experiments/` — the explicit exception: complete reference notebooks for study.
- `tests/` — `pytest` + `tests/test_eval.py` (DeepEval) + `eval_dataset.json`.
- `docs/adr/` — architecture decision records. `architecture.dsl` — C4 model.
- `app/` — Streamlit (imports from `src/`). `scripts/` — one-off utilities.

---

## Commit gate — run before every commit

- [ ] `from __future__ import annotations` at top of every module
- [ ] All functions typed (PEP 604 `X | None`); public functions have NumPy docstrings
- [ ] No `print()` / `console.print()` / `sys.exit()` outside the CLI layer
- [ ] CLI: result on stdout (one `[succeeded]` line or `--json`); everything else on stderr
- [ ] Log calls use structlog kwargs — no f-strings, no `%`-interpolation of payload
- [ ] Event names are stable `snake_case` identifiers, not sentences
- [ ] `configure_logging()` called once at the entrypoint only
- [ ] Runs bind the full `uuid7().hex` `run_id` via `bound_contextvars` (workers: clear, then bind)
- [ ] Retries use `stamina` with capped attempts + total time, transient errors only
- [ ] All config through `settings`; every credential `SecretStr`
- [ ] No secrets, PII, or real participant data in code, logs, tests, fixtures, task briefs or plans
- [ ] Pydantic validates all external data; AI responses never trusted raw
- [ ] `uv.lock` committed and in sync with `pyproject.toml` (`uv lock --check`)
- [ ] ADR written for any decision with a rejected alternative
- [ ] `make test` · `make format` · `make lint` all clean
- [ ] `make docker-build` succeeds
- [ ] Commit message follows Conventional Commits

## Stop conditions

Stop and ask when: a change isn't additive, a file outside the agreed scope needs
editing, a secret or PII appears, an eval threshold would regress, a destructive
edit lacks a capability audit, real data would reach an OpenCode Go model or a file it
reads, or you're unsure why a line is needed.

---

## Detail rules — `.github/docs/prompts/rules/` (path-scoped)

**Read the rules that match before you plan or edit.** Claude Code adds a rule by itself
once a matching file is opened. OpenCode has no such loading: it starts with `python-core`
only (`instructions` in `opencode.jsonc`), so read the others from this table. The
specialist agents carry theirs (`scripts/build_opencode_agents.py`).

| File | Covers |
|---|---|
| `python-core.md` | any `.py` — style, types, docstrings, Polars/pandas, errors, async |
| `observability.md` | logging / redaction / settings / retry paths |
| `cli-patterns.md` | `cli.py`, `errors.py`, `__main__.py`, `scripts/`, `commands/` |
| `provenance.md` | manifests, caches, event logs, intake, `runs/`, `reports/` |
| `testing-and-eval.md` | `tests/**`, `conftest.py`, `eval_dataset.json` |
| `dbt-sql.md` | `*.sql`, `dbt_project.yml`, dbt `models/` / `macros/` / `snapshots/` |
| `project-scaffold.md` | `pyproject.toml`, `Dockerfile`, `compose.yaml`, `Makefile`, CI, pre-commit, `opencode.jsonc`; repo layout |
| `architecture-docs.md` | `docs/**/*.md` (ADRs too), `*.dsl`, `README.md` |
| `ai-sdk-patterns.md` | `src/ai/**`, providers, guardrails, schemas, agents |
| `streamlit-patterns.md` | `app/**`, `pages/**` |
| `git-workflow.md` | `.github/**`, `CHANGELOG.md`, `.gitignore`; branches, commits, PRs |
| `learning-mode.md` | agent-requested (teaching depth, stage calibration) |
