---
name: review
description: Production-readiness review of the working tree — lint, format, types, tests, lock sync, then a static standards audit. Report only, no fixes.
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/review_context.sh:*), Bash(uv run:*), Bash(git diff:*), Bash(git ls-files:*)
model: opus
effort: xhigh
context: fork
agent: standards-reviewer
background: false
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/review.md, shared with
     OpenCode: edit that file, not this one.
     Runs on `standards-reviewer`: the built-in Plan and Explore agents never see AGENTS.md
     (ADR-0015).
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/review_context.sh`

!`cat .github/docs/prompts/commands/review.md`
