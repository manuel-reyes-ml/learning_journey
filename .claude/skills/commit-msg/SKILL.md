---
name: commit-msg
description: Generate a conventional-commits message for the currently staged changes. Does not commit.
argument-hint: "[optional scope hint]"
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/commit_msg_context.sh:*), Bash(git diff:*), Bash(git log:*)
model: haiku
effort: medium
context: fork
agent: standards-reviewer
background: false
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/commit-msg.md, shared with
     OpenCode: edit that file, not this one.
     Runs on `standards-reviewer`: the built-in Plan and Explore agents never see AGENTS.md
     (ADR-0015).
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/commit_msg_context.sh`

!`cat .github/docs/prompts/commands/commit-msg.md`
