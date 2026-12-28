---
name: labels
description: Create or update the standard GitHub label taxonomy for a repo and regenerate the label reference. WRITES TO GITHUB.
argument-hint: "[owner/repo — optional, defaults to current]"
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/labels_run.sh:*), Bash(gh label list:*), Bash(gh repo view:*)
model: haiku
effort: medium
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/labels.md, shared with
     OpenCode: edit that file, not this one.
     NOT `context: fork`, on purpose: it writes to GitHub, so it runs where you can see it.
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/labels_run.sh $ARGUMENTS`

!`cat .github/docs/prompts/commands/labels.md`
