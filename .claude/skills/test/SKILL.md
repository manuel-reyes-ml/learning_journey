---
name: test
description: Run the pytest suite and interpret the results, flagging fixture and hygiene gaps. Report only, no fixes.
argument-hint: "[optional]"
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/test_context.sh:*), Bash(uv run pytest:*)
model: sonnet
effort: high
context: fork
agent: standards-reviewer
background: false
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/test.md, shared with
     OpenCode: edit that file, not this one.
     Runs on `standards-reviewer`: the built-in Plan and Explore agents never see AGENTS.md
     (ADR-0015).
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/test_context.sh`

!`cat .github/docs/prompts/commands/test.md`
