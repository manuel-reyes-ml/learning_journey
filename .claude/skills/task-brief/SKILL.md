---
name: task-brief
description: Generate a complete Agent Task Brief for a GitHub Issue number — Gate 1, no implementation.
argument-hint: "[issue-number]"
allowed-tools: Read, Grep, Glob, Write, Bash(cat:*), Bash(bash .github/scripts/task_brief_context.sh:*)
model: opus
effort: xhigh
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/task-brief.md, shared with
     OpenCode: edit that file, not this one.
     NOT `context: fork`, on purpose: it saves the brief to .github/plans/ (ADR-0007), which
     .claude/settings.json allows. Plan mode refuses every write, so switch to Manual first.
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/task_brief_context.sh $ARGUMENTS`

!`cat .github/docs/prompts/commands/task-brief.md`
