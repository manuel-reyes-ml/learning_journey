---
description: Generate a complete Agent Task Brief for a GitHub Issue number — Gate 1, no implementation.
agent: plan-cloud
model: opencode-go/kimi-k3.1-pro#high
---

<!-- Two level-1 bang-backtick lines only. Shell lives in .github/scripts/task_brief_context.sh; the body at
     .github/docs/prompts/commands/task-brief.md is instructions-only. Bang-backtick substitution is
     single-pass, so shell written inside the imported body never executes (ADR-0003).
     Do not add ad-hoc bang-backtick lines here — extend the script instead (ADR-0005).
     NEVER put a bang right before a backtick anywhere in this comment: the harness runs
     that as shell, comments included (found 2026-11-19; guarded by
     scripts/tests/test_command_templates.py). -->

!`bash .github/scripts/task_brief_context.sh $ARGUMENTS`

!`cat .github/docs/prompts/commands/task-brief.md`
