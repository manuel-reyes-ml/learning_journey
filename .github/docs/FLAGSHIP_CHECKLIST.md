# 🚩 Flagship Checklist — Definition of Done

> A project is **flagship / production-grade** only when every core box below is ticked, plus the
> capability packs it touches. Human commit is the final gate — nothing ships below this bar.
> Synced to roadmap **v10.0**. Canonical copy lives at `.github/docs/FLAGSHIP_CHECKLIST.md`;
> per-repo copies go to `docs/FLAGSHIP_CHECKLIST.md`. Check it before pinning the repo.
>
> **Standards source:** `AGENTS.md` (contract) + `.github/docs/prompts/rules/` (detail). Where this checklist
> and a rule file disagree, the rule file wins and this file gets a correction.

**Project:** `<name>`  ·  **Roadmap stage:** `[ ] 1 Internal AI Builder  [ ] 2 AI-Focused DE/AE  [ ] 3 Applied AI Eng / FDE`
**Packs:** `[ ] DE  [ ] ML  [ ] LLM/RAG  [ ] Agentic`

---

## 0. The 40-second scan  *(a reviewer forms a judgement fast — win the top of the README first)*
- [ ] First line states **what it is + who it's for + why it's different**, finance-framed, with the
      honest label: **AI-powered** where the model does the core job (PostCheck, PolicyPulse, AFC,
      FormSense) · **AI-assisted** where a deterministic core decides (DataVault, Crucible)
- [ ] **Problem** (domain-specific, not generic) and **outcome** appear in the first ~200 words
- [ ] **Demo GIF (15–30s) and/or live demo link** above the fold
- [ ] One row of **functional badges** only (CI, coverage, version, license, eval-gate) — no vanity badges
- [ ] Reader can tell what it does **without reading code**

## 1. Repo hygiene & production standards
- [ ] `pyproject.toml` + committed **`uv.lock`** are the single dependency source — **zero** `requirements.txt`
- [ ] `src/` layout · `py.typed` present · fully typed source (PEP 604 unions)
- [ ] **`from __future__ import annotations`** as the first line of every module
- [ ] **`structlog`** via `ProcessorFormatter` — event name is a stable `snake_case` key, all data in
      kwargs. **No f-strings and no `%s`/`%d` interpolation of payload data.** `redact_pii` is the
      last processor before the renderer; tracebacks never carry locals
- [ ] `configure_logging()` called **once at the entrypoint**; no library-level `basicConfig()`
- [ ] **CLI output (Rich):** only the CLI layer prints or exits — no `print()` / `console.print()` /
      `sys.exit()` in library code. stdout carries only the result (one `[succeeded]` line or
      `--json`); progress, warnings, errors and logs go to stderr; uv-style errors, traceback only
      with `--traceback`
- [ ] All config through **`pydantic-settings`** (`settings`) — no raw `os.environ` reads
- [ ] Retries via **`stamina`** — capped attempts *and* total time, jittered, transient errors only;
      SDK clients built with `max_retries=0` (one retry layer)
- [ ] Formatting/linting by **`ruff`** (`format` + `check`) — Black and standalone isort are retired
- [ ] Conventional Commits · semver · clean, readable commit history
- [ ] `Dockerfile` builds and runs using **`uv sync --frozen`** for the dependency layer and
      **`uv sync --locked`** for the final sync — never `pip install`
- [ ] `.env.example` present with **empty** values · `.env` gitignored
- [ ] Agent harness committed — `AGENTS.md` · `CLAUDE.md` · `opencode.jsonc` · `.github/docs/prompts/` ·
      `.claude/` · `.opencode/` — generated files current (`make harness-check`); no
      `settings.local.json` or `CLAUDE.local.md` committed
- [ ] "No vibe coding": every line understood and reviewed before merge (incl. AI-suggested code)

## 2. Testing & CI
- [ ] `pytest` suite passes locally and in CI
- [ ] Coverage ≥ **80%** line coverage of `src/` (`--cov-fail-under=80`); AFC guardrails ≥ 90%
- [ ] **GitHub Actions** green: lint (ruff) · format check · types (mypy) · tests · **eval gate** —
      merge-blocking through a **repository ruleset** on `main` (require a PR and the `quality` check;
      block force-push and deletion)
- [ ] CI installs with **`uv sync --locked`** (fails on a stale lock; never re-resolves —
      `--frozen` skips the staleness check, CORRECTION 65)
- [ ] Workflow hardening: `permissions: contents: read` · every action pinned to a full commit SHA
      (release in a comment) · `persist-credentials: false` · repo setting *Require actions to be
      pinned to a full-length commit SHA* turned on
- [ ] CI never calls a live API: recorded cassettes replayed with `--record-mode=none`; cassettes hold no keys
- [ ] `conftest.py` carries the **`_reset_structlog`** fixture (`cache_logger_on_first_use=False`)
      and **`_no_retry_sleeps`** (`stamina.set_active(False)`)
- [ ] Load-bearing log events have **field-level assertions** via `structlog.testing.capture_logs`,
      plus an **end-to-end PII sink test** (console, JSON stderr, JSONL file)
- [ ] CLI contract tests: exit codes · stdout/stderr split · `--json` parses · `LOG_FORMAT=json` is pure JSON
- [ ] `pre-commit` Tier A hooks (gitleaks · ruff · `uv-lock` · harness drift) + Conventional Commits on
      `commit-msg`, installed with `make hooks`; every hook also runs in CI (hooks ⊂ CI, CORRECTION 21)

## 3. Documentation & architecture  *(your cross-project README standard)*
- [ ] README leads with the three headings, **in this order**: **① Production · ② Cost · ③ Architecture**,
      then the **🧪 Evaluation** table directly after ③
- [ ] **① Production** — where it runs, what depends on it, deploy path, monitoring, reliability posture,
      the blocking eval gates. *A stack list is not a production claim.*
- [ ] **② Cost** — the number **and the mechanism** behind it, with the reliability SLA it held to.
      *Explicitly optional for FormSense and AFC — never manufacture one.*
- [ ] **③ Architecture** — diagram + C4 + ADRs + contracts, with the decisions behind them
- [ ] **`docs/adr/`** present, starting with `0001-record-architecture-decisions.md`; one template only
      (MADR 4.0 **or** Nygard — MADR records carry a **Confirmation** section); every decision with a
      **real rejected alternative** has a record
- [ ] Superseded ADRs **marked with a pointer** — never deleted or edited in place
- [ ] **`architecture.dsl`** (Structurizr) is the single C4 model source
- [ ] **C4 Context** on every project · **C4 Container** on the four flagships (DataVault, PolicyPulse,
      Crucible, PostCheck — CORRECTION 33); each diagram self-scored against the c4model.com checklist
- [ ] Mermaid diagrams are **exported** from the DSL via `make diagrams` — never hand-authored; render
      checked on GitHub (strict mode), with the SVG export embedded if it breaks
- [ ] **Evaluation-metrics table** with thresholds/gates; every figure quoted from `runs/<run_id>/`
- [ ] **15–30s demo GIF**
- [ ] **"What I Learned"** section (finance-to-tech narrative hook)
- [ ] Quick start is **3 steps, copy-paste**, and current (stale commands erode trust fast)
- [ ] README stays ~one screen + links; deep docs pushed to `/docs`
- [ ] **Résumé bullets: 4–6 max**, each answering Production, Cost or Architecture — anything answering
      none is cut. Numbers only where defensible in an interview; substitute scale/reliability outcomes
      otherwise. **Never invent a figure to fill the shape.**
- [ ] **No diagrams on the résumé** — parsers skip images. Architecture goes as *text* + repo link.

## 4. Evaluation gates  *(your #1 differentiator — gated, not asserted)*
- [ ] Eval runs on a **labeled set** of **30+ cases** (AFC ≥ 60 base cases, PostCheck 200 frozen), not a
      single happy-path example — incl. edge cases, out-of-scope questions, adversarial and PII-probing
      inputs; each case has a stable `id` and a `category`
- [ ] Thresholds are **blocking** in CI (regression = no merge, enforced by the `main` ruleset)
- [ ] Baseline met: Answer Relevancy > 0.80 · Faithfulness > 0.85 · Hallucination rate < 0.15
- [ ] Raised bar met where it applies: **Faithfulness > 0.90 · Hallucination rate < 0.10 for AFC *and* Crucible**
- [ ] `HallucinationMetric` threshold written in the installed DeepEval's direction — ≥ 4.3 scores
      consistency, so the gates are `threshold=0.85` / `0.90`; a suite on `0.15` passes almost anything
- [ ] *(PostCheck)* classification gates instead of RAG scores: false-NIGO rate · false-CRITICAL rate ·
      false-CRITICAL vs the flattened baseline · report-format conformance · per-substrate parity
- [ ] Agentic components also gated on **Tool Correctness** (deterministic) and **Task Completion**
- [ ] **GEval** criterion defined where no built-in metric fits (e.g. FormSense schema adherence)
- [ ] **Judge** built explicitly from `settings` (DeepEval has no `DEEPEVAL_MODEL`); judge provider ≠
      generator provider, or a cross-judge κ on a ≥ 20% subset is reported; the **Claude API or Azure
      OpenAI** for real/proprietary eval data (CORRECTION 68) — in a public synthetic repo, the judge the scope records
- [ ] The README says where the LLM-judged gate runs: CI (synthetic data, judge key as a repository
      secret), or `make eval` when CI has no key; real-data evals never run in CI
- [ ] **Earned-overlay proven:** any ML / re-extraction / loop overlay **beats its baseline**, or it doesn't ship
- [ ] Scratch results in `logs/evaluation/` (gitignored); the published run copied to
      `runs/<run_id>/eval_results.json` beside its manifest, and the README table quotes that file

## 5. Security & data hygiene
- [ ] **No real client data** (SSNs/DOBs/account numbers) anywhere — synthetic only; `data/synthetic/`
      is the only committed data directory
- [ ] Every credential typed **`SecretStr`**, unwrapped only at the client constructor
- [ ] Three PII layers intact and none doing another's job: the **`redact_pii` processor** in the
      structlog chain · `SecretStr` on credentials · **masking helpers at display boundaries**
- [ ] LLM output passes the **response-side PII scan** before display (a fourth, separate control)
- [ ] Secrets **never logged** (a `test_logging_no_secrets`-style test enforces it)
- [ ] No secrets/keys/tokens in code, tests, notebook output, or history
- [ ] No prompt or completion **bodies** logged at INFO — shape, counts and ids only
- [ ] Inputs validated (Pydantic/schema) at trust boundaries · dependencies reviewed
- [ ] **Routing by data class holds** (runtime, CORRECTION 68 · ADR-0012): real data reaches only the
      **Claude API or Azure OpenAI** (`settings.data_class` defaults to `"real"`; any other provider or
      judge on it fails at startup); fallback stays between those two, else fails closed; no
      free/training-eligible tiers on project data
- [ ] **Agent data boundary** (CORRECTION 67 · ADR-0010): OpenCode Go agents denied `data/raw|processed|outputs`
      in `opencode.jsonc` and every agent; `guard.py` blocks writes there; no real values in Issues,
      task briefs, plans, commit messages or PR text
- [ ] Threat-model ADR once the project adds RAG, tools or autonomy — OWASP Top 10 for LLM Applications
      (2026) + OWASP Top 10 for Agentic Applications, with the unmitigated items listed
- [ ] *(Regulated systems — DataVault, PostCheck)* every public figure clears the **"would I say this in a
      deposition"** test; regulatory constraints that shaped the design are documented as an ADR

## 6. Reproducibility & provenance
- [ ] Env + seeds pinned (**`uv.lock` committed and in sync**); rerun is deterministic/idempotent where applicable
- [ ] Only idempotent operations are retried; any retried write carries an **idempotency key**
- [ ] **Run manifests** persisted: `run_id` · git SHA · config/params hash · data-snapshot version · seeds
- [ ] Full `uuid7().hex` `run_id` bound with **`bound_contextvars(...)`** (workers: clear, then bind),
      so context never bleeds between runs
- [ ] LLM output replayable: content-addressed response cache (provider · model · params · prompt);
      no `temperature` sent to Claude (API 2026-10-21); exact `response.model` in the manifest
- [ ] Operational logs (`logs/`, gitignored) kept **separate** from durable audit/provenance artifacts (`runs/`)
- [ ] *(Research projects)* overfitting-budget ledger / OOS-peek log **version-controlled** as evidence

---

<!-- ===== CAPABILITY PACKS — complete the ones ticked at the top ===== -->

<details>
<summary><b>🟦 DE PACK</b></summary>

- [ ] Canonical schema documented; changes are intentional and noted
- [ ] Data-quality checks: join keys, null-handling, dtype enforcement, no dup keys where unique
- [ ] Idempotent reruns · scheduling/orchestration shown (Airflow/cron) if it's a pipeline
- [ ] Lineage: input source + version/hash; backfill/rollback path documented
- [ ] Data contracts and freshness SLAs stated where downstream consumers exist
- [ ] Export integrity (headers align, opens in Excel) if applicable
- [ ] **dbt** (if present): engine pinned in `uv.lock` · marts contract-enforced with the grain stated
      and tested · unit tests on transformation logic · source freshness · `dbt build` merge-blocking in CI
</details>

<details>
<summary><b>🟩 ML PACK</b></summary>

> Under v10.0, ML is a **compressed literacy module inside Stage 3**, not a career stage.
> Adaptation sequence: **Prompt → RAG → Fine-tune → Distill.** This pack applies when a project
> actually carries a model — it is not a target to reach for. AFC's S1 meta-labeling classifier is
> the scoped exception (CORRECTION 47).

- [ ] **Model card** in repo (intended use · out-of-scope · limitations · failure modes), re-reviewed on model change
- [ ] Baseline-vs-candidate metrics table; candidate **beats baseline** on the primary metric
- [ ] Experiment tracking (MLflow run id · params); seed + run count reported
- [ ] Dataset version + train/val/test split disclosed; **leakage check** done
- [ ] *(AFC / Crucible)* `test_no_lookahead` · `test_ml_purging` (purged walk-forward + embargo) ·
      `test_calibration_train_only` in CI; pre-registration committed before the holdout; BH-FDR family
- [ ] Reported: AUC-PR · Brier · calibration curve · precision@k · lift vs base rate — or the model is
      published as **REJECTED**
- [ ] Serving/monitoring impact noted (latency, drift signals)
</details>

<details>
<summary><b>🟪 LLM / RAG PACK</b></summary>

- [ ] Eval gates wired (DeepEval/RAGAS/GEval) with **before→after** regression
- [ ] Prompts **versioned**; prompt changes pass eval before promotion
- [ ] Retrieval config documented (chunking, top-k, embedding model, store: ChromaDB/Neo4j)
- [ ] **Cost & latency budget** reported (tokens/call, est. $/run, p95) — feeds README **② Cost**
- [ ] Per-query observability: provider · model · tokens · latency · cost · guardrail status,
      logged as structlog kwargs with `query_id` bound to contextvars
- [ ] **Routing by data class** enforced (real data → Claude API or Azure OpenAI only, fails closed; never free/training-eligible tiers)
- [ ] Output validated (Pydantic) · PII + prompt-injection surface handled
- [ ] Per-run budget cap from `settings` · SDK `max_retries=0` · MCP tools read-only and annotated
- [ ] ADR records the retrieval strategy and its rejected alternative
</details>

<details>
<summary><b>🟧 AGENTIC PACK</b></summary>

- [ ] Type declared (**workflow vs agent**, per Anthropic's taxonomy) + **autonomy tier**
      (read-only / draft / write / irreversible), stated in both the ADR and the README
- [ ] **Action space = least privilege** (exact tools + scopes; nothing broader)
- [ ] Loop spec: trigger → plan → act → check → retry · exits: max iters + cost/action caps
- [ ] 🛑 **Human sign-off gate before any irreversible action** *(Crucible live trade)* — no
      auto-approve, no timeout-approve, no confidence-threshold bypass
- [ ] 🛑 **Kill-switch present and tested**, halting execution independently of the agent loop;
      kill-switch events logged (`killswitch_engaged`)
- [ ] `human_signoff_required` emitted whenever an irreversible action awaits approval
- [ ] **Eval scores never authorize execution** — a PASS means threshold met, not cleared to act
- [ ] Full action **audit log** written; provenance ties results to code+data
- [ ] Backtest/paper and live paths separated **in the type system**, not by a runtime flag
- [ ] *(Trading)* deterministic engine owns every entry/exit; the LLM never places or times a trade
- [ ] *(Trading)* **no P&L, returns, or account figures** in any public artifact — ever
- [ ] Trajectory / tool-use eval run; disclaimer present (not financial advice)
- [ ] A2A: N/A for solo tools; note if multi-agent (defer to Stage 3)
</details>

---

### ✅ Final gate
- [ ] Commit gate in `AGENTS.md` run clean (every item)
- [ ] `make test` · `make format` · `make lint` · `make eval` · `make docker-build` · `make harness-check` all pass
- [ ] I (human) reviewed the full `git diff` and every box above before committing
- [ ] Repo is worthy of being a **pinned** flagship
