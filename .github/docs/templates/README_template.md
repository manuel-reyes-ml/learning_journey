<!--
=====================================================================
 FLAGSHIP README STANDARD  (copy to <repo>/README.md and fill <...> tokens)
 Synced to roadmap v10.0 · Correction 18 (Production / Cost / Architecture)
 · C28 (Python 3.14) · C42 (dual agent harness) — see CORRECTION 45 · C67 (data boundary).
 Design rules:
   • The header + demo carry the 40-second scan: what → why-different → outcome → demo.
   • The first three SECTIONS are, in order: ① Production · ② Cost · ③ Architecture,
     then 🧪 Evaluation directly after ③. Everything else follows them.
     Order changes; content does not.
   • Badges are FUNCTIONAL only (CI, coverage, version, license, eval-gate). No vanity badges.
   • Required by the cross-project standard: Mermaid diagram (GENERATED from architecture.dsl),
     C4 Context, docs/adr/, Dockerfile, eval table, 15–30s demo GIF, "What I Learned".
   • Keep the top scannable; put depth in <details> blocks. If it needs a TOC, it's too long —
     push deep docs to /docs and link them.
   • Lead with the FINANCE domain framing — it's the domain edge; use it in the first line.
   • The title label is an honesty rule: "AI-powered" where the model does the core job
     (PostCheck, PolicyPulse, AFC, FormSense); "AI-assisted" where a deterministic core
     decides (DataVault, Crucible).
 HONESTY DISCIPLINE (binding): use a number only where you could defend it in an interview.
   Where a metric can't be shared, substitute scale + reliability outcomes. Never invent a
   figure to fill a token. Every figure must clear the "would I say this in a deposition" test.
 DISCLOSURE: no absolute dollar amounts, participant/plan data, client identifiers, or
   identifying record volumes. Crucible: no P&L, returns, or account figures — ever.
=====================================================================
-->

# <Project Name> — <one-line, finance-framed value prop>
<!-- e.g. "AFC — AI-powered predictive trigger analysis for small-cap stocks, with statistical rigor built in"
     e.g. "FormSense — AI-powered document operations for retirement-plan distribution processing" -->

[![CI](https://img.shields.io/github/actions/workflow/status/manuel-reyes-ml/<repo>/ci.yml?style=flat-square&label=CI)](https://github.com/manuel-reyes-ml/<repo>/actions)
[![Coverage](https://img.shields.io/codecov/c/github/manuel-reyes-ml/<repo>?style=flat-square)](https://codecov.io/gh/manuel-reyes-ml/<repo>)
[![Python](https://img.shields.io/badge/python-3.14-blue?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Eval gate](https://img.shields.io/badge/faithfulness-%E2%89%A5<0.85>-success?style=flat-square)](#-evaluation)
[![License](https://img.shields.io/badge/license-<MIT>-green?style=flat-square)](LICENSE)
[![Roadmap stage](https://img.shields.io/badge/roadmap-stage_<N>-8A2BE2?style=flat-square)](#-context--roadmap)
<!-- Eval badge: baseline is ≥0.85 faithfulness. Use ≥0.90 ONLY for AFC and Crucible. -->

> **The problem.** <2–3 sentences, domain-specific. What real, messy problem does this solve, and for whom?
> Generic dies here — "RAG over PDFs" is invisible; "RAG over retirement-plan documents to answer
> distribution-eligibility questions" signals domain thinking.>

> **The outcome.** <One defensible result. Prefer scale + reliability over a headline number:
> "cuts manual review to a documented exception path"; "reconciles N synthetic plan-years nightly at
> a 99.x% match rate"; "beats the momentum baseline on walk-forward expectancy". If you can't defend
> the number in an interview, state the scale and the reliability instead — that is not a weaker claim.>

### ▶️ Demo
<!-- 15–30s GIF (autoplays inline) AND/OR a live link. Host: Streamlit / HF Spaces / Gradio. -->
![demo](docs/assets/demo.gif)
**Live demo:** <https://…>  ·  **Walkthrough (2 min):** <https://…>

---

## ① 🏭 Production
<!-- Where it RUNS and who DEPENDS on it. A stack list is not a production claim — if nothing
     depends on it and nothing watches it, say so honestly and describe it under Architecture. -->

- **Runs on:** <deploy target — Docker on <host> / ECS / scheduled job> · **cadence:** <daily 06:00 ET>
- **Depended on by:** <the downstream consumer, team, or process — or "portfolio demo only">
- **Deploy path:** GitHub Actions → `uv sync --locked` → Docker image → <target>
- **Observability:** `structlog` — JSONL file via `--log-file`, JSON on stderr with
  `LOG_FORMAT=json` (stdout carries only the result); canonical events `<event_a>`,
  `<event_b>`; run context bound via a full-`uuid7` `run_id` contextvar
- **Reliability:** <success rate over N runs> · <freshness / SLA> · retries via `stamina`
  (<N> attempts, <T>s total cap, transient only) · failure path: <retry → alert → manual review>
- **Blocking gates to merge:** ruff · mypy · pytest (≥ 80% coverage) · pre-commit (gitleaks, harness
  drift) · `dbt build` (if dbt) · **eval thresholds** (see [Evaluation](#-evaluation)) — a ruleset on `main`

## ② 💰 Cost
<!-- The number AND the mechanism, with the reliability it held to. A saving that hides a
     regression is a bait-and-switch — always state the SLA the change respected.
     OPTIONAL for FormSense and AFC. DataVault's will be thin by design (disclosure limits).
     DELETE this section rather than manufacture one. -->

- **Unit economics:** <est. $ per run / per 1k queries> · <tokens per call in/out> · <p95 latency>
- **What changed and why:** <e.g. moved bulk extraction to the Batch API with prompt caching,
  reserving the larger model for <specific step>; cut cost-per-document by <relative delta>>
- **Mechanism:** <sizing / prompt caching / response cache / partitioning / model routing / Batch API — name it>
- **Reliability held:** <the SLA or eval threshold that did NOT regress while cost fell>
- **Manual effort removed:** <hours per cycle, or the step eliminated — no dollar conversion>

## ③ 🏗️ Architecture

<!-- GitHub renders Mermaid in strict mode. If the exported view renders wrong, embed the
     Structurizr `-format svg` export instead — both come from the same DSL. -->
```mermaid
%% GENERATED — do not hand-edit. Source: architecture.dsl · regenerate with `make diagrams`
flowchart LR
    A[<input / source>] --> B[<core capability>]
    B --> C[<validation / eval gate>]
    C --> D[<output / action>]
    C -.->|below threshold| E[<human review / fallback>]
```

- **C4 Context:** [`docs/diagrams/context.md`](docs/diagrams/context.md) <!-- required on every project -->
- **C4 Container:** [`docs/diagrams/container.md`](docs/diagrams/container.md) <!-- the four flagships: DataVault, PolicyPulse, Crucible, PostCheck -->
- **Model source:** [`architecture.dsl`](architecture.dsl) (Structurizr DSL — single source, exported to Mermaid)
- **Decisions:** [`docs/adr/`](docs/adr/) — <N> records. Key ones:
  - [`0002-…`](docs/adr/0002-….md) — <decision>; rejected <alternative> because <reason>
  - [`0003-…`](docs/adr/0003-….md) — <decision>; rejected <alternative> because <reason>
- **Contracts:** Pydantic schemas in `src/<package>/schemas/`; validated at every trust boundary
- **Layer boundaries:** <one line on what each layer may return>

<!-- DATA QUALITY & RELIABILITY — how a DE project shows production rigor without a separate
     "DE section". 2–3 lines. Omit entirely for non-pipeline projects. -->
**Data quality & reliability.** <Orchestration + cadence (e.g. Airflow DAG, daily run)> ·
<idempotent reruns / no duplicate keys; retried writes carry an idempotency key> ·
<null-handling + dtype enforcement> · <lineage: source + snapshot version>.

---

## 🧪 Evaluation
> Accuracy is the product, so it's **gated in CI**, not hoped for. Thresholds block the merge.

| Metric | Tool | Threshold (gate) | Latest |
|--------|------|------------------|-------:|
| <Faithfulness / groundedness> | <DeepEval / RAGAS> | ≥ <0.85> | <0.xx> |
| <Answer relevancy> | <DeepEval> | ≥ 0.80 | <0.xx> |
| <Hallucination (consistency)> | <DeepEval ≥ 4.3> | ≥ <0.85> (rate < <0.15>) | <0.xx> |
| <Context relevance / recall> | <RAGAS> | ≥ <0.xx> | <0.xx> |
| <Tool correctness / task completion> | <DeepEval agentic> | <1.00 / ≥0.80> | <0.xx> |
| <Field-extraction accuracy> | <GEval> | ≥ baseline | <0.xx> |

<!-- PostCheck: replace the RAG rows with its classification gates — false-NIGO rate · false-CRITICAL
     rate · false-CRITICAL vs the flattened baseline · report-format conformance · per-substrate parity. -->
- **Labeled set:** <N ≥ 30> cases incl. edge, out-of-scope, adversarial and PII-probing inputs, each
  with a stable `id` and `category`
- **Judge:** <provider · model>, not the generator's provider <or: cross-judge κ = <0.xx> on a ≥ 20% subset>
  · **gate runs in:** <CI on synthetic data | `make eval` when CI has no judge key>
- **Source of every number:** [`runs/<run_id>/eval_results.json`](runs/) beside its manifest
- **Raised bar** applies to AFC and Crucible only: faithfulness > 0.90, hallucination rate < 0.10
<!-- Earned-overlay note: any ML/loop overlay ships only if it beats its baseline on the labeled set. -->

<!-- MODEL CARD — include this line ONLY for projects that train/fine-tune a model
     (AFC S1 meta-labeling classifier — CORRECTION 47; Crucible prediction engine;
     FormSense Stage-3 fine-tuned extractor). Delete it for RAG-only / rules-only / ETL projects. -->
📋 **Model card:** intended use, limitations, and failure modes → [`docs/MODEL_CARD.md`](docs/MODEL_CARD.md)

---

## 🚀 Quick start
<!-- 3 steps max, copy-paste. pyproject.toml + uv.lock are the single source of deps. -->
```bash
git clone https://github.com/manuel-reyes-ml/<repo>.git && cd <repo>
uv sync --locked             # exact locked env; fails loudly if uv.lock is stale
cp .env.example .env         # add keys; never commit real secrets
uv run python -m <package> --help
```
Docker:
```bash
docker build -t <repo> . && docker run --env-file .env <repo>
```

---

<details>
<summary><b>🧠 How it works — key design decisions</b></summary>

<!-- 3–6 decisions with the *why* and the tradeoff. Each one that had a real rejected
     alternative should ALSO exist as an ADR — link it. -->
- **<Decision>:** <what you chose> because <why>; tradeoff was <what you gave up>. → [`ADR-000N`](docs/adr/)
- **<Decision>:** …
</details>

<details>
<summary><b>🧰 Tech stack</b></summary>

| Layer | Tools |
|-------|-------|
| Language | Python 3.14 (standard GIL build) · SQL |
| Env / packaging | uv (`uv.lock`) · pyproject.toml · `src/` layout · `py.typed` |
| <Data / lakehouse> | <Polars (pandas at template/plotting boundaries) · DuckDB · Parquet · dbt (pinned in uv.lock) · Airflow> |
| CLI | argparse · Rich (stdout = result, stderr = logs) |
| <Model / inference> | <Anthropic SDK (primary) · Azure OpenAI — the two providers for real data · <others — synthetic data only>> |
| <Vector / graph> | <ChromaDB · Neo4j (GraphRAG)> |
| Observability | structlog · stamina · pydantic-settings |
| Eval | DeepEval · RAGAS · GEval |
| Serving / infra | <FastAPI · Docker · AWS ECS/S3> |
| Architecture docs | Structurizr DSL → Mermaid · C4 · ADR |
| Quality | pytest · ruff · mypy · GitHub Actions |
</details>

<details>
<summary><b>📁 Project structure</b></summary>

```
<repo>/
  AGENTS.md            # agent contract — single source (OpenCode · Cursor · Claude Code)
  CLAUDE.md            # @AGENTS.md import + Claude-only addenda
  opencode.jsonc       # OpenCode config (root, not .opencode/)
  architecture.dsl     # Structurizr C4 model — single source
  .opencode/           # agents/ · commands/ — executor harness (OpenCode in Cursor);
                       #   agent bodies GENERATED, frontmatter hand-edited
  .claude/             # planner/reviewer harness (Claude Code) — never writes data/
    settings.json      #   plan mode · deny list · PreToolUse hook
    hooks/guard.py     #   blocks commits/pushes, secrets, and any write under data/
    skills/            #   thin stubs → shared prompts
    agents/ rules/ output-styles/   # GENERATED — `make harness-gen`, never hand-edited
  .cursor/             # rules/*.mdc (standards source) · commands/ · hooks/
  .github/
    workflows/ci.yml   # ruff · mypy · pytest · eval gate · pre-commit (incl. harness drift)
    docs/prompts/      # shared prompt bodies — one body, many harness wrappers
    docs/templates/    # README · MODEL_CARD · task brief
    scripts/           # context scripts for commands/skills
    plans/             # plan artifacts (the only path a planner may write)
  src/<package>/
    py.typed
    cli.py · errors.py   # the only code that prints or exits (Rich, uv-style errors)
    config/settings.py   # pydantic-settings — the only place env is read
    observability/       # configure_logging() + redact_pii processor
    <core/>              # signature capability
    ai/                  # provider · schemas · guardrails · observability
    schemas/             # Pydantic contracts
  tests/               # unit · integration · test_eval.py · eval_dataset.json · cassettes/
  runs/<run_id>/       # manifest.json + eval_results.json — published runs committed
  docs/
    adr/               # architecture decision records (0001-…)
    diagrams/          # generated Mermaid exports
    assets/demo.gif
  scripts/             # build_claude_agents.py · build_claude_rules.py · build_opencode_agents.py · one-offs
  .pre-commit-config.yaml  # gitleaks · ruff · harness-drift checks
  Makefile             # one spelling per task — hooks, CI and humans call the same target
  pyproject.toml       # requires-python = ">=3.14" — the single Python declaration
  uv.lock              # committed — exact pins + hashes
  Dockerfile           # python:3.14-slim · ships none of the agent harness
  .env.example
```

🤖 **Built with AI coding agents, human-reviewed.** Every change passes diff review before merge; the
standards live in [`AGENTS.md`](AGENTS.md) and the harness design in [`docs/adr/`](docs/adr/).
**Heads-up:** opening this repo in Claude Code runs `.claude/hooks/guard.py` — a local,
read-only PreToolUse safety gate — once you accept workspace trust. Review it first, as you
should for any repository's `.claude/` directory.</details>

<!-- ===== CAPABILITY SECTIONS — keep ONLY the ones this project uses ===== -->

<details>
<summary><b>🟪 LLM / RAG details</b></summary>

- **Retrieval:** <chunking · top-k · embedding model · reranker> · store: <ChromaDB / Neo4j>
- **Prompts:** versioned in `src/<package>/prompts/`; changes go through eval before promotion.
- **Cost & latency:** <tokens/call · est. $/run · p95 ms> — mirrored in **② Cost**.
- **Routing by data class:** real (finance/proprietary) data → the **Claude API or Azure OpenAI** only,
  failing closed rather than falling back elsewhere; other providers on synthetic or public data only;
  provider and data class from `settings` (`ai_provider`, `data_class`); never free/training-eligible tiers.
- **Guardrails:** Pydantic output validation · response-side PII scan before display ·
  prompt-injection surface · threat model recorded as an ADR (OWASP Top 10 for LLM
  Applications 2026 · OWASP Top 10 for Agentic Applications).
- **Reproducibility:** no `temperature` sent to Claude (API 2026-10-21); answers replay from a
  content-addressed response cache, and each run manifest records the exact model id.
- **Observability:** per-query provider · model · tokens · latency · cost · guardrail status,
  logged as structlog kwargs with `query_id` bound to contextvars.
</details>

<details>
<summary><b>🟧 Agentic & safety</b> (autonomous loops / trading / actions)</summary>

- **Type & autonomy:** <workflow vs agent, Anthropic taxonomy> · tier: <read-only / draft / write / irreversible>.
- **Tools & permissions:** <exact tools + least-privilege scopes>.
- **Loop:** trigger → plan → act → check → retry; exits: <max iters · cost cap>.
- **🛑 Human oversight:** sign-off gate on irreversible actions — no auto-approve, no
  timeout-approve, no confidence-threshold bypass · **kill-switch** present & tested, halting
  independently of the agent loop; `human_signoff_required` and `killswitch_engaged` events logged.
- **Eval scores never authorize execution** — a PASS means threshold met, not cleared to act.
  *(Crucible: deterministic engine owns every trade; the LLM never places or times one.)*
- **Provenance:** run manifests (`run_id` · git SHA · data-snapshot version · seeds) make every result reproducible.
- **⚠️ Disclaimer:** research/educational; not financial advice. No P&L, returns, or account figures.
</details>

---

## 📚 What I Learned
<!-- 3–5 honest bullets: a hard bug, a tradeoff you'd revisit, a domain insight that shaped
     the design. The finance-to-tech narrative hook lives here. -->
- <lesson 1>
- <lesson 2>

## 🗺️ Context & roadmap
<!-- One line placing this in the three-stage transition:
     Stage 1 Internal AI Builder → Stage 2 AI-Focused Data Engineer / Analytics Engineer
     → Stage 3 Applied AI Engineer / Forward Deployed Engineer track. -->
Stage <N> of a finance→AI-engineering roadmap. <One line on where this fits.>

## 📄 License
<MIT> — see [LICENSE](LICENSE). Sample data is synthetic; no real client data is included.
