---
name: draft-issue
description: Draft a production-grade GitHub Issue from a one-line goal. Outputs Markdown; does not create the Issue.
argument-hint: "[one-line goal]"
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/draft_issue_context.sh:*), Bash(gh issue list:*), Bash(find:*), Bash(ls:*)
model: opus
effort: xhigh
context: fork
agent: standards-reviewer
background: false
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/draft-issue.md, shared with
     OpenCode: edit that file, not this one.
     Runs on `standards-reviewer`: the built-in Plan and Explore agents never see AGENTS.md
     (ADR-0015).
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/draft_issue_context.sh`

!`cat .github/docs/prompts/commands/draft-issue.md`
