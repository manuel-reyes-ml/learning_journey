# ADR-0011 — Command stubs use expansion-free shell; the Issue number reaches `/task-brief` through its context script

- **Status:** Accepted (2026-12-01) — recorded retroactively
- **Date:** 2026-12-01 (decision taken and implemented 2026-11-19)
- **Deciders:** Manuel Reyes
- **Related:** ADR-0003 (command context loading), ADR-0005 (command shell trust boundary),
  ADR-0007 (dual-harness plan writes)

> **Why retroactive:** the eighteen command stubs, `.github/scripts/task_brief_context.sh`
> and the `/task-brief` body all cited this decision as "ADR-0006" from the 2026-11-19
> session, but no record was ever written, and 0006 is subagent routing. This file records
> the decision from those comments; the citations now point here.

## Context

Each command has one shared body (`.github/docs/prompts/commands/<name>.md`) and a thin
stub per harness that runs a context script with a level-1 `!` line (ADR-0003). Two
harness differences broke that design on Claude Code:

- **Claude Code statically checks every `!` command before running it** and refuses any
  that contains shell expansion ("Contains simple_expansion"), command substitution or
  brace expansion (anthropics/claude-code#43713, #11645). All nine Claude stubs used
  `${CLAUDE_PROJECT_DIR}` inside `!`, so none of them had ever run.
- **Argument substitution differs.** `$1` interpolates in an OpenCode command template
  and stays literal in a Claude Code skill body. A shared body that reads `$1` works in
  one harness and silently fails in the other.

## Decision

1. **No expansion of any kind inside a `!` line in a Claude stub** — no `${...}`, no
   `$(...)`, no braces. Relative paths only; expansion-free `!` lines do execute at
   level 1 (verified on this harness).
2. **No `!` immediately before a backtick anywhere in a stub, comments included** — the
   harness runs it as shell.
3. **Shared bodies never read `$1`.** `/task-brief`, the one command that takes an
   argument, gets it through its context script: `task_brief_context.sh` prints
   `ISSUE_NUMBER=<n>` as its first line, and the body reads that line. OpenCode passes
   `$1` to the script; Claude Code invokes the script with the number through the Bash
   tool.

## Alternatives considered

**Keep `${CLAUDE_PROJECT_DIR}` and wait for the checker to relax.** Rejected: the stubs
never ran, and nothing signalled it — the failure was silent.

**Per-harness copies of the `/task-brief` body.** Rejected: two bodies drift; the
one-body rule (ADR-0003) is the point of the layout.

## Consequences

The stubs depend on being run from the repository root (relative paths). The argument
path for `/task-brief` differs per harness but converges on one line of script output,
which the body treats as its only source of the number.

## Falsifier

Revisit if Claude Code allows `${CLAUDE_PROJECT_DIR}` in `!` lines, or if either harness
changes how command arguments reach a template.
