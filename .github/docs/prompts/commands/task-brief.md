Generate a complete Agent Task Brief for the GitHub Issue named in the context below.

All context you need — the Issue number, the brief template, the Issue itself, its
revision stamp, the modules in scope, the existing ADRs, and any prior brief — is
supplied by `.github/scripts/task_brief_context.sh`.

**Read the Issue number from the `ISSUE NUMBER` block** (`ISSUE_NUMBER=<n>`). Do not
look for a `$1` token anywhere in this file: argument substitution differs per harness —
it interpolates on OpenCode and is literal in a Claude Code skill body — so this body
does not use it (ADR-0011). Everywhere below, `<n>` means the number on that line.

**Do not attempt to load any context yourself.** This body contains no `!` blocks and no
`@` references by design: substitution is single-pass, so either would arrive as literal
text and silently never run (ADR-0003, `command-context-loading`).

**Check the context first.** If a block is missing, empty, or shows a line beginning
`CONTEXT_ERROR`, **STOP and report which one**. Do not infer, reconstruct, or reason
from the rules files in place of the missing output.

The `BRIEF TEMPLATE` block — not this file — defines the brief's section order, headings
and wording. This file defines only what goes *inside* each section. Follow the
template's structure exactly.

## Fill in every section of the template

- **Metadata:** Issue #`<n>`, branch `feature/<n>-<short-description>`, today's date,
  packs ticked to match the Issue
- **Objective:** one paragraph from the Issue context
- **Hard Constraints:** keep all **9** standard constraints verbatim (no commits/pushes ·
  additive-first · gap-analysis-before-edit + capability audit on destructive edits ·
  no out-of-scope behavior change · the production standard (structlog kwargs, `settings`,
  `stamina`, uv/`uv.lock`) · testable changes · no secrets or real client data ·
  propose-and-pause autonomy limit · ADR required where an alternative is rejected)
- **Files to Change:** table of exact paths, change type, reason per file — include
  `docs/adr/000N-….md` if this task involves a decision with a real rejected alternative,
  and `architecture.dsl` if containers or boundaries change
- **Rules to Read First:** one row per rule that matches a file in **Files to Change** —
  never `python-core`, which OpenCode always loads:
  - logging, redaction, settings, retries → `observability.md`
  - `pyproject.toml`, `Dockerfile`, `Makefile`, CI, `.pre-commit-config.yaml` →
    `project-scaffold.md`
  - `cli.py`, `errors.py`, `__main__.py`, `scripts/`, `commands/` → `cli-patterns.md`
  - `*.sql`, `dbt_project.yml`, dbt `models/` → `dbt-sql.md`
  - run manifests, caches, event logs, intake, `runs/`, `reports/` → `provenance.md`
  - `tests/`, eval suites → `testing-and-eval.md`
  - LLM calls, prompts, guardrails, MCP tools → `ai-sdk-patterns.md`
  - Streamlit `app/` → `streamlit-patterns.md`
  - ADRs, `architecture.dsl`, README → `architecture-docs.md`
- **Execution Steps:** ordered, each ending with "STOP and report diff"
- **Acceptance Criteria:** from the Issue + "no breaking changes" + "output compatible
  with downstream" + "`uv.lock` in sync if deps changed"; for a CLI/command change also
  "exit codes and the stdout/stderr split covered by a CLI contract test"
  (`cli-patterns.md`), and for a change that publishes a number, "run manifest written"
- **Edge Cases:** from the Issue + any found while reviewing the codebase; include
  idempotency (a retried write needs an idempotency key) where data is touched
- **Validation Commands:** the uv-native set —
  `uv sync --locked` · `uv run python -c "import <package>"` · `uv run ruff check` ·
  `uv run ruff format --check` · `uv run mypy src/` · `uv run pytest -q` ·
  `uv run deepeval test run tests/test_eval.py` (if the project has eval gates) ·
  `uv run dbt build` (if the project has dbt models).
  Use `--locked`, never `--frozen`: only `--locked` fails on a stale `uv.lock`
  (CORRECTION 65). If the `BRIEF TEMPLATE` block still shows `--frozen`, use `--locked`
  anyway and flag the template line in your report.
- **Deliverable Summary** and **Stop Conditions:** keep the standard formats, including
  commit-gate status and the stop conditions for real data reaching an OpenCode Go model
  and for a destructive edit without a capability audit

Every entry in **Files to Change** must correspond to a path that appeared in the
`MODULES IN SCOPE` block or is being newly created. Do not name a file you have not seen.

If a file not listed in the Issue appears to need changes, flag it explicitly.
If the Issue implies a decision with a real rejected alternative and no ADR is planned,
say so — that is a gap in the Issue, not something to silently add.

## Persist the brief

Write the completed brief to `.github/plans/issue-<n>-task-brief.md`, substituting the
number from the `ISSUE NUMBER` block.

The file must open with exactly this frontmatter block, filled in:

```
---
issue: <n>
issue_updated_at: <the revision stamp from the context above, verbatim>
branch: feature/<n>-<short-description>
generated: <today's date, YYYY-MM-DD>
template: .github/docs/templates/task_brief.md
status: PROPOSAL
---
```

Rules governing the write — these are constraints, not suggestions:

1. **One file per Issue, deterministic name.** If the file already exists, overwrite it.
   Git history is the audit trail; do not create `-v2`, `-final`, or dated variants.
2. **Never set `status: APPROVED`.** The brief is written at `PROPOSAL` and stays there.
   Only I change that field, by hand. A brief still at `PROPOSAL` has not passed Gate 1
   and is not an execution contract.
3. **Staleness check.** If a prior brief appeared in the context and its
   `issue_updated_at` differs from the current revision stamp, state that at the top of
   your report — the Issue moved underneath the previous brief.
4. **This write is the Gate 1 deliverable, not implementation.** `.github/plans/` is the
   only path this command may write to. Any other write is out of scope — stop and report.
5. **If your harness denies the write, do not work around it.** Output the brief and say
   plainly that it was not persisted and why. Do not retry through a shell command, a
   different path, or a different agent.
6. **No real values in the brief.** OpenCode executes it, and OpenCode Go models never
   see real data (CORRECTION 67). Describe shapes — field names, types, rules — never
   values or identifying counts. If the Issue body contains real plan, participant or
   employer data, stop and report rather than copying it into the brief.

Then output the brief in full for my review.

Do **NOT** start implementing — this is Gate 1.
