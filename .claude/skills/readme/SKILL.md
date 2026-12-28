---
name: readme
description: Draft a production-grade README from the repo and the flagship template. Outputs Markdown; does not write files.
argument-hint: "[optional]"
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/readme_context.sh:*), Bash(git log:*), Bash(find:*), Bash(ls:*), Bash(head:*)
model: opus
effort: high
context: fork
agent: standards-reviewer
background: false
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/readme.md, shared with
     OpenCode: edit that file, not this one.
     Runs on `standards-reviewer`: the built-in Plan and Explore agents never see AGENTS.md
     (ADR-0015).
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/readme_context.sh`

!`cat .github/docs/prompts/commands/readme.md`
