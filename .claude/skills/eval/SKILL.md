---
name: eval
description: Run the AI evaluation suite and report scores against thresholds (RAG, agentic, GEval), and confirm the CI gate is real.
argument-hint: "[optional]"
allowed-tools: Read, Grep, Glob, Bash(cat:*), Bash(bash .github/scripts/eval_context.sh:*), Bash(uv run deepeval:*), Bash(grep:*)
model: sonnet
effort: high
context: fork
agent: eval-guardian
background: false
disable-model-invocation: true
---

<!-- STUB. The instructions are in .github/docs/prompts/commands/eval.md, shared with
     OpenCode: edit that file, not this one.
     Runs on `eval-guardian`, which carries the thresholds and can run the suite.
     Never write a bang right before a backtick, or the arguments placeholder, in this
     comment: both are live here too (ADR-0011).
     Guarded by scripts/tests/test_command_templates.py. -->

!`bash .github/scripts/eval_context.sh`

!`cat .github/docs/prompts/commands/eval.md`
