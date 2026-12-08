# Templates, PR template and data-rule review — 2 December 2026

Applies on top of the 1 December harness patch. Records the rulings, the capability audit
for the PR template rewrite, and what is still open.

## Rulings (Manuel, 2 Dec 2026)

| # | Decision | Where it landed |
|---|---|---|
| 1 | Issue titles keep `[<area>] <concise outcome>` | `git-workflow.mdc` now matches the Issue template and `/draft-issue` |
| 2 | 🧪 Evaluation sits directly after ③ Architecture | README template, `architecture-docs.mdc`, `testing-and-eval.mdc`, `/readme` body, flagship checklist |
| 3 | PR template rebuilt on production practice from real projects | `.github/pull_request_template.md`, `/pr-prep` body — audit below |
| 4 | Agents keep CORRECTION 67 (Claude for all data and code; OpenCode for code and synthetic data only). Project code: real and synthetic data to the **Claude API or Azure OpenAI** only; Gemini, the OpenCode Go models and every other provider on synthetic data | roadmap CORRECTION 68, ADR-0012, AGENTS.md, CLAUDE.md, six rules, three agent prompts, two command bodies, all templates, README, guide banners |
| 5 | AGENTS.md current; `dbt-sql.mdc` accepted and deployed; `make harness-check`; Codex brief archived by hand | AGENTS.md (four flagships), `dbt-sql.mdc` header, `Makefile`, `dual_harness_analysis.md` tree |

## PR template — capability audit

The rewrite keeps every item; most move, a few are now enforced by CI or the `AGENTS.md`
commit gate instead of a checkbox.

| Old section / item | New home |
|---|---|
| Packs active | Type of change → **Packs touched** |
| Objective (problem, deliverable) | **What and why** |
| Scope — in / out | What and why → **How** and **Not in this PR** |
| What changed — files list, approach | **How** (by area); GitHub's Files tab is the file list |
| Architecture & decisions (5 items) | **Decisions and docs** (4 items; README line now includes 🧪 Evaluation) |
| Acceptance criteria, no change outside scope | **Acceptance criteria** |
| Downstream compatibility | Impact and risk → **User- or downstream-facing change** |
| Validation commands + results | **How it was tested** (same commands) |
| uv.lock single source · typed · structlog kwargs · CLI layer · settings · stamina · Conventional Commits | CI (`ruff`, `mypy`, `uv-lock` hook) and the `AGENTS.md` commit gate; Merge checklist line 2; `redact_pii` in Merge checklist line 5 |
| Reproducibility — env, seeds, config, determinism | **Reproduce with** line; seeds and idempotency in the ML / DE packs |
| `run_id` binding | `AGENTS.md` commit gate |
| Numbers from `runs/<run_id>/` | How it was tested → **Numbers quoted** |
| Security & data hygiene (8 items) | **Merge checklist** (real values, real data on Claude, secrets/PII/bodies in logs, `SecretStr`, deposition test); gitleaks in CI; dependencies → Impact and risk; input validation → commit gate |
| Risks / edge cases / rollback | **Impact and risk** |
| Reviewer notes, screenshots | **Reviewer notes** |
| AI assistance | **AI assistance** (adds *what the tools did*) |
| Linking — `Closes #` | Top of **What and why** |
| Capability packs (DE, ML, LLM/RAG, Agentic) | Unchanged structure; LLM/RAG routing and judge lines follow CORRECTION 68 |

**Added:** Conventional Commit title rule; Type of change with a Breaking-change line
(Kubernetes' "What type of PR is this?"); user-facing change feeding the CHANGELOG
(Kubernetes release-note block); "To do before or after merge" (dbt Labs); dependency
line; "what the AI tools did" (Ghostty's disclosure policy).

## Still open

- **PostCheck's third substrate** is local Ollama on synthetic data (C33 §9) and the
  PolicyPulse AMD substrate benchmark uses one too. The rule allows both; keeping them is
  a scope decision. `docs/index.html` still lists Ollama for PostCheck and Crucible.
- **Project scope documents** are not in this repository and were not updated.
- **Guides** under `getting_started/` carry banners, not rewrites.
- **`qwen-ctx.modelfile`** (repo root) is an Ollama artifact; archive or delete it.
- **CI runs `uv run pytest scripts/tests`**, but `scripts/tests/` does not exist in the
  repository (pre-existing).
- **Codex brief:** move `.github/docs/templates/vscode_codex_task_brief.md` to
  `.github/docs/templates/archive/` with `git mv` — the analysis tree now points there.

## Sources

- Kubernetes PR template and release-note guide — `kubernetes.dev/docs/guide/release-notes`
- Google eng-practices, "Writing good CL descriptions" — `google.github.io/eng-practices`
- dbt Labs analytics PR template — `docs.getdbt.com/blog/analytics-pull-request-template`
- Ghostty AI policy — `github.com/ghostty-org/ghostty/blob/main/AI_POLICY.md`
- PostHog PR template (Problem · Changes · How did you test this?) — `github.com/PostHog`
