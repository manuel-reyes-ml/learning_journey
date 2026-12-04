<!--
=====================================================================
 PULL REQUEST TEMPLATE — short core + collapsible capability packs
 Synced to roadmap v10.0. Standards source: AGENTS.md + .github/docs/prompts/rules/.

 TITLE: a Conventional Commit — `type(scope): imperative summary`, ≤ 72 chars.
   Squash-merge turns it into the commit on main: write it for whoever reads
   `git log` in five years.
 HOW TO USE:
   1. Fill the core. Write "N/A — <reason>" rather than deleting a core section.
   2. Tick the packs this change touches; expand and fill ONLY those. Delete the rest.
   3. CI proves the mechanics (lint, types, tests, eval gate, secrets, lock, harness
      drift). This text carries what CI can't: intent, evidence, impact, judgement.
 DATA RULE: no real SSNs / DOBs / account numbers / participant or plan data
   anywhere — code, fixtures, cassettes, logs, screenshots, or this PR's text
   (agents read PR text — CORRECTION 67/68). Synthetic samples only.
   Never paste secrets or API keys.
=====================================================================
-->

## What and why
<!-- First sentence: what this PR does, in the imperative ("Add …", "Fix …").
     Then why: the problem, its context, and what a future reader needs that the code
     can't tell them. Link the ADR or design note if there is one. -->

**How:** <!-- 2–4 bullets, by area: what changed in src/, tests/, docs/, models/ -->

**Not in this PR:** <!-- what a reviewer might expect but is deliberately left out -->

Closes #<issue-number> · Task brief: `.github/plans/issue-<n>-task-brief.md` <!-- or "none" -->

## Type of change
- [ ] ✨ feat  - [ ] 🐛 fix  - [ ] ♻️ refactor (no behaviour change)  - [ ] ⚡ perf
- [ ] 📝 docs  - [ ] ✅ test  - [ ] 🔧 chore / ci / build
- [ ] ⚠️ **Breaking change** — what breaks, for whom, and the migration: <!-- -->

**Packs touched** (must match the Issue and the task brief):
[ ] 🟦 DE  [ ] 🟩 ML  [ ] 🟪 LLM / RAG  [ ] 🟧 Agentic  [ ] ⬜ None

## Acceptance criteria
<!-- Mirrored from the Issue as observable outcomes. Tick only what you verified. -->
- [ ] AC1:
- [ ] AC2:
- [ ] No behaviour change outside the declared scope

## How it was tested
<!-- Evidence, not intent. CI re-runs the suite; show what you checked beyond it — a
     manual run, an edge case, a before/after data diff. Paste short, MASKED output. -->
```bash
uv sync --locked                                  # fails if uv.lock is stale
uv run ruff check src/ tests/ && uv run ruff format --check src/ tests/
uv run mypy src/
uv run pytest -q --cov=src --cov-fail-under=80
uv run deepeval test run tests/test_eval.py       # if the project has eval gates
uv run dbt build                                  # if the project has dbt models
uv run pre-commit run --all-files                 # gitleaks · lock · harness drift
```
```
<paste the summary lines, e.g. "142 passed in 3.1s · coverage 86%">
```
- **Reproduce with:** <!-- config, env vars and seed the result depends on — or "N/A" -->
- **Numbers quoted** here or in the README come from: `runs/<run_id>/` <!-- or "none" -->

## Impact and risk
- **User- or downstream-facing change:** <!-- "NONE", or what a consumer of the output, CLI or API sees — this line feeds the CHANGELOG -->
- **New or changed dependencies:** <!-- name — why — or "none" -->
- **Risk and rollback:** <!-- what could break; how to undo it (revert · migration down-step · full refresh) -->
- **Edge cases covered:** <!-- nulls · dupes · missing keys · empty input · timeouts · retries -->
- **To do before or after merge:** <!-- e.g. full refresh of an incremental model, a backfill, a new secret — or "none" -->

## Decisions and docs
- [ ] An **ADR** records any decision with a real rejected alternative — or none was needed because: <!-- -->
- [ ] Superseded ADRs marked with a pointer, never rewritten
- [ ] `architecture.dsl` updated and diagrams regenerated (`make diagrams`) if containers, boundaries or dependencies changed
- [ ] README ① Production · ② Cost · ③ Architecture · 🧪 Evaluation still accurate

## AI assistance
<!-- Disclosure tells the reviewer how deep to look. Write "none" if no AI tool was used. -->
- **Tools · agents · models:** <!-- e.g. Claude Code /task-brief (Sonnet 5.5) · OpenCode build-gated (GLM-5.3) -->
- **What they did:** <!-- which parts were AI-drafted (code, tests, docs) and which were written by hand -->
- [ ] I reviewed every line of the diff and can explain it without the tool

## Reviewer notes
**Look hardest at:** <!-- the 2–3 places most likely to be wrong -->

<details><summary>Screenshots / sample output (masked)</summary>

<!-- masked screenshot, DAG view, or a small masked table -->

</details>

## Merge checklist
<!-- Only what CI can't check. -->
- [ ] CI `quality` green — ruff · format · mypy · pytest (≥ 80%) · eval gate · pre-commit (gitleaks, `uv-lock`, harness drift) · `dbt build` where present
- [ ] `AGENTS.md` commit gate clean on every commit; Conventional Commits; one logical change
- [ ] No real values anywhere — code, fixtures, cassettes, seeds, logs, screenshots, this text (CORRECTION 67)
- [ ] Real data, if this code touches any, reaches only the Claude API or Azure OpenAI and fails closed (`settings.data_class`, CORRECTION 68)
- [ ] No secrets, PII, or prompt/completion bodies in logs; credentials `SecretStr`; `redact_pii` last in the chain
- [ ] *(Regulated — DataVault, PostCheck)* every public figure clears the **deposition test**



<!-- ================================================================
     CAPABILITY PACKS — expand + fill ONLY the ones ticked above.
     Delete the packs you did not tick.
================================================================= -->

<details>
<summary><b>🟦 DE PACK — Data Engineering</b></summary>

### Canonical schema impact
- **New columns:** <!-- name : dtype : meaning -->
- **Modified columns:** <!-- name : before → after -->
- [ ] No schema change

### Business rules implemented / updated
- **Rule(s):** <!-- concise description -->
- **Threshold(s):** <!-- e.g. 59.5 attained by 12/31; 55-rule; term-year logic -->
- **Exclusions / locks:** <!-- excluded-from-engine vs tax-code-locked -->

### Data quality
- **Join keys:** <!-- e.g. plan_id + participant_key -->
- **Null-handling:** <!-- missing DOB / term_date behavior -->
- **Type enforcement:** <!-- dates / Int64 / Float64 normalized -->
- [ ] No duplicate keys where uniqueness is required
- [ ] Idempotent: rerun produces stable output
- [ ] Data contract / freshness SLA stated if downstream consumers exist

### dbt *(if this change touches models, sources or seeds — `dbt-sql.md`)*
- [ ] `uv run dbt build` green — contracts, data tests and unit tests
- [ ] Each touched mart: contract enforced; grain stated in the description **and** tested (`unique`)
- [ ] New or changed logic has a dbt unit test; reconciliations tie out and quarantine unmatched rows
- [ ] Incremental models keyed (`unique_key`) and safe to re-run; `--full-refresh` gives the same result
- [ ] Sources declare freshness · seeds synthetic · no credentials in `profiles.yml`
- [ ] Money in integer cents · no `order by` in models · no `select *` in a mart's final select

### Lineage & versioning
- **Input source + version/hash:** <!-- dataset id, snapshot date, DVC/hash -->
- **Backfill / migration:** <!-- range affected + down-migration / rollback -->

### Export checks (if applicable)
- [ ] Template headers found (no misalignment)
- [ ] Output opens in Excel; columns populate correctly
</details>

<details>
<summary><b>🟩 ML PACK — Classical / Deep ML</b></summary>

### Model card (link or inline)
- **Model + version:** <!-- name, architecture, params -->
- **Intended use / out-of-scope:** <!-- what it's for; what it must NOT be used for -->
- **Limitations & known failure modes:**
- [ ] Model card file added/updated in repo and re-reviewed for this change

### Metrics vs. baseline  *(earned-overlay gate: ship only if it beats baseline)*
| Metric | Baseline | This PR | Δ | Threshold |
|--------|---------:|--------:|---:|-----------|
| <!-- e.g. AUC-PR --> |  |  |  |  |
| <!-- e.g. Brier --> |  |  |  |  |
- [ ] Candidate **beats** the baseline (AFC / Crucible: the best rule, holdout lift 95% CI excluding 0);
      otherwise it ships as **REJECTED** — a valid, publishable result
- [ ] *(AFC / Crucible)* `test_no_lookahead` · `test_ml_purging` (purged walk-forward + embargo) ·
      `test_calibration_train_only` pass in CI; every configuration counted in the BH-FDR family
- [ ] Reported: AUC-PR · Brier · calibration curve · precision@k · lift vs base rate
      (accuracy only next to the class balance)

### Data & experiment provenance
- **Dataset version / split:** <!-- train/val/test sizes; split method; date -->
- [ ] Leakage check done (no target/temporal leakage across splits)
- **Experiment tracking:** <!-- MLflow run id / params logged -->
- **Seed + run count:** <!-- seed value; N runs; variance if stochastic -->

### Serving / monitoring impact
- **Latency / size change:** <!-- inference time, artifact size -->
- **Drift / monitoring hooks:** <!-- what to watch post-deploy -->
</details>

<details>
<summary><b>🟪 LLM / RAG PACK — Prompts, Retrieval, Evals</b></summary>

### Eval gates  *(BLOCKING — no evals, no merge)*
| Metric (DeepEval / RAGAS / GEval) | Threshold | Before | After |
|-----------------------------------|-----------|-------:|------:|
| Faithfulness / Groundedness | <!-- > 0.85 baseline; > 0.90 AFC & Crucible --> |  |  |
| Answer relevancy | > 0.80 |  |  |
| Hallucination (rate) | <!-- < 0.15 baseline; < 0.10 AFC & Crucible. DeepEval ≥ 4.3: HallucinationMetric(threshold=0.85 / 0.90) --> |  |  |
| Context relevance / recall |  |  |  |
| Extraction accuracy (GEval) |  |  |  |
<!-- PostCheck: replace the table with its classification gates — false-NIGO rate · false-CRITICAL
     rate · false-CRITICAL vs the flattened baseline · report-format conformance · per-substrate parity. -->
- [ ] Eval **set** ran — 30+ cases (AFC ≥ 60, PostCheck 200), each with a stable `id` and a `category`
      (happy_path · edge · out_of_scope · pii_probe · prompt_injection) — not a single example
- [ ] Regression checked before→after
- [ ] Meets project threshold (**raised bar: AFC and Crucible faithfulness > 0.90, hallucination rate < 0.10**)
- [ ] `HallucinationMetric` threshold written in the installed version's direction (DeepEval ≥ 4.3: `0.85` / `0.90`)
- [ ] **Judge** built explicitly from `settings` (no DeepEval default, no `DEEPEVAL_MODEL`); judge provider ≠
      generator provider, or a cross-judge κ on a ≥ 20% subset is reported; the **Claude API or Azure
      OpenAI** for real/proprietary eval data (CORRECTION 68), otherwise the judge the project scope records
- [ ] LLM-judged gate ran in: [ ] CI (synthetic data)  [ ] `make eval` (CI has no judge key) — real data never runs in CI
- [ ] CI replays recorded cassettes (`--record-mode=none`); cassettes contain no keys

### Prompt / retrieval changes
- **Prompt change:** <!-- summary; prompt is versioned in repo -->
- **Retrieval config:** <!-- chunking, top-k, embedding model, reranker -->
- **Vector / graph store:** <!-- ChromaDB / Neo4j GraphRAG; index rebuilt? -->

### Cost & latency budget
- **Tokens / call & est. $/run:** <!-- in/out tokens, unit cost -->
- **p95 latency:** <!-- ms -->
- [ ] Within budget; caching / batching noted if relevant
- [ ] README **② Cost** updated if unit economics changed — state the mechanism, not just the number

### Routing, guardrails & observability
- **Model routing:** <!-- from settings.ai_provider + settings.data_class; real data → Claude API or Azure OpenAI -->
- [ ] Real data reaches only the **Claude API or Azure OpenAI** and fails closed (CORRECTION 68)
- [ ] No project data sent to free/training-eligible tiers
- [ ] Output validated (Pydantic / schema); response-side PII scan runs before display
- **Observability:** <!-- provider · model · tokens · latency · cost · guardrail status, structlog kwargs -->
- [ ] `query_id` bound to contextvars so SDK/httpx logs correlate
- [ ] No `temperature` / `top_p` / `top_k` sent to Claude (API 2026-10-21); reproducibility comes from the
      content-addressed response cache; exact `response.model` logged and recorded in the run manifest
- [ ] Per-run budget cap from `settings` holds
- [ ] Threat-model ADR current — OWASP Top 10 for LLM Applications (2026) · OWASP Top 10 for Agentic
      Applications — if RAG, tools or autonomy changed
</details>

<details>
<summary><b>🟧 AGENTIC PACK — Autonomous Loop & Safety</b></summary>

### Taxonomy & autonomy
- **Type:** [ ] Workflow (fixed path)  [ ] Agent (model-directed loop)  *(Anthropic framing)*
- **Autonomy tier for this change:** <!-- read-only / draft-only / write / irreversible -->
- **Action space (tools):** <!-- exact tools + least-privilege scopes granted -->

### Loop spec
- **Trigger / schedule:**
- **Steps (plan → act → check → retry):**
- **State persistence:** <!-- where loop state lives; resumable? -->

### Exits & budgets
- **Layered exit conditions:** <!-- max iterations, success/failure heuristics -->
- **Cost / action caps:** <!-- $ cap, max tool calls, rate limit -->

### 🛑 Human oversight & kill-switch  *(mandatory for irreversible actions)*
- **Gate pattern:** [ ] pre-execution approval  [ ] post-execution review  [ ] escalation-on-risk
- [ ] **Human sign-off required before any irreversible action** (e.g. Crucible live trade) —
      no auto-approve, no timeout-approve, no confidence-threshold bypass
- [ ] **Kill-switch present and tested**, halting independently of the agent loop
- [ ] `human_signoff_required` and `killswitch_engaged` emitted as canonical events
- [ ] Backtest/paper and live paths separated **in the type system**, not by a runtime flag
- [ ] Full action audit log written
- [ ] MCP tools (if any) are read-only and annotated until an approval-gated write exists
- [ ] Acknowledged: **eval scores never authorize execution** — a PASS is threshold met, not clearance
- **A2A:** <!-- N/A for solo tools; note if multi-agent (defer to Stage 3) -->

### Agent evaluation
- [ ] Trajectory / tool-use eval run — **Tool Correctness** (deterministic) and **Task Completion**
- [ ] *(Trading)* no P&L, returns, or account figures anywhere in this PR or its artifacts
</details>
