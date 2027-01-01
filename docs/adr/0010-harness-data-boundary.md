# ADR-0010 — Claude models may read real data; OpenCode Go models get code and synthetic data only

- **Status:** Accepted (2026-12-01)
- **Date:** 2026-12-01
- **Deciders:** Manuel Reyes
- **Supersedes:** ADR-0008 (local-planner fitness); the local-model routing in ADR-0001 §2, §5, §6 and §9
- **Related:** ADR-0001 (harness architecture), ADR-0007 (dual-harness plan writes),
  ADR-0012 (the run-time rule for project code) ·
  roadmap CORRECTION 67 (supersedes C41 §5, C41 §7 and C42 §7)

> **Amended by ADR-0014 (2026-12-27):** decision 2 did not hold for OpenCode's built-in
> `explore` and `general`, which run on their own permissions. The shell and edit denies now
> also sit in `policies`, which every agent obeys. OpenCode's `grep` tool is still not covered.

## Context

Until November 2026 the privacy boundary for the agent harnesses rested on a local
model. Regulated work — the proprietary 1099 / DataVault production repository (Track
A) — stayed on OpenCode with a local Ollama plan model (CORRECTION 41 §5), and Claude
Code was never opened there (CORRECTION 42 §7), behind a deny-all tripwire.

That boundary no longer exists:

- **The local models failed in use.** Qwen3.5 9B fabricated repository findings on five
  runs out of five (ADR-0008) and fell short for planning and analysis. The CORRECTION 41
  §7 falsifier fired; Ollama and LM Studio were removed from `opencode.jsonc` in
  November 2026. Since then every OpenCode agent, including session titles, runs on a
  cloud model.
- **ADR-0008's fallback became the only path.** With no fit local model, regulated-repo
  planning had no agent author at all.
- **Daybright approved Claude models for real data** (stated by Manuel, December 2026).
  No approval covers the OpenCode Go providers.

Two facts about the Claude path shape the decision:

- On a consumer plan (Free, Pro, Max, Ultra), a privacy setting decides whether
  Anthropic trains on Claude Code sessions: on, data is kept 5 years and may be used for
  training; off, 30 days. Team, Enterprise and API use is under commercial terms with no
  training by default.
- Claude Code can send a transcript to Anthropic through `/feedback` (also `/bug`,
  `/share`) and the post-survey "look at your session" prompt, and it keeps session
  transcripts in plaintext under `~/.claude/projects/` for 30 days by default.

## Decision

**Data access is split by model family, and the roles follow it.**

| | Claude models (Claude Code) | OpenCode Go models (OpenCode) |
|---|---|---|
| Repository code | ✅ | ✅ |
| Synthetic data | ✅ | ✅ |
| Real participant data | ✅ **read-only** | ❌ **never** |
| Role | plans and reviews | executes the approved task brief |

1. **Claude Code may read real data**, read-only, in the proprietary repository, under
   four conditions: model training is off in the Claude privacy settings; the
   transcript-sharing paths are disabled (`DISABLE_FEEDBACK_COMMAND`,
   `CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY`, `DISABLE_ERROR_REPORTING` in
   `.claude/settings.json`); no agent writes real data (`guard.py` and `settings.json`
   deny writes under `data/raw|processed|outputs`); and findings carry masked values
   only.
2. **OpenCode Go models never see real data.** `opencode.jsonc` denies `read` on
   `.env*` and `data/raw|processed|outputs` for every agent; every agent with a shell
   denies any command that names those directories; the build agents deny edits there.
3. **Real values never cross from the Claude side to the OpenCode side.** Task briefs,
   plans, issues, commit messages, PR text and fixtures describe shapes — field names,
   types, rules — never values or identifying counts. OpenCode reads the brief, so the
   brief is the boundary.
4. **Public repositories stay synthetic-only** (CORRECTION 41 §3). Real data in a public
   repo, or staged for Git anywhere, is a disclosure whoever reads it; `gitleaks` and
   `detect-private-key` in pre-commit remain the commit-time control.
5. **The Track A tripwire is retired.** Its deny-all `.claude/settings.json` and
   stop-only `CLAUDE.md` give way to a read-only Claude configuration with the same
   controls as point 1, plus no web access in that repository.

## Alternatives considered

**Keep the local-model boundary.** Rejected on evidence: ADR-0008's probe and the
CORRECTION 41 §7 falsifier. A boundary built on a model that fabricates findings is a
boundary that produces wrong plans.

**No agent ever touches real data.** The honest fallback ADR-0008 already accepted —
regulated planning by hand. Rejected now that an approved model exists: it leaves the
most intricate domain work, where review matters most, with no reviewer.

**Let both harnesses read real data.** Rejected: no approval covers the OpenCode Go
providers. Their retention varies by model (0 days to "not ZDR"), a model can drop out
of the Go privacy table while still being served (GLM-5.2, December 2026), and the
executor never needs values to change code.

**Move real data outside the repository.** Kept as the stronger option rather than
rejected: if Track A's data lives outside the working tree, OpenCode's
`external_directory` rule asks before any access, which no in-repo pattern can match.
Adopt it if the falsifier below fires.

## Consequences

**Positive.** Regulated work gets a planner and a reviewer again. The rule is simple to
state and to check: one model family reads data, the other never does. The brief, the
one artifact that crosses between harnesses, is already the Gate 1 checkpoint.

**Negative — accepted.**
- Real data reaches Anthropic's servers under the plan's retention terms. The approval
  and the privacy setting are the controls; both are outside this repository and must be
  rechecked when the plan changes.
- Local transcripts hold what a session read, for 30 days by default.
- OpenCode's path and shell denies cannot see inside a recursive `grep`/`find` from the
  repo root, or inside the output of a test or pipeline that prints real rows. In a tree
  that holds real data, anything that reads it is run by the human, not through
  OpenCode.
- Path-matching denies over-match a few harmless commands (any command naming
  `data/raw`).

**Propagation.** `AGENTS.md`, `CLAUDE.md`, `opencode.jsonc`, every OpenCode agent's
frontmatter, `.claude/settings.json`, `.claude/hooks/guard.py`, the `security-auditor` and
`pattern-scout` prompts, the `/readme` and `/task-brief` bodies, and
`project-scaffold.mdc`. Not done here: the Track A repository's own files, and the
scope documents.

## Verification

- Claude Code, in a repository with `data/raw/x.csv`: Read succeeds; Edit is blocked by
  `guard.py` (exit 2).
- OpenCode, any agent: opening `data/raw/x.csv` and running `head data/raw/x.csv` are
  both denied.
- `claude.ai/settings/data-privacy-controls` shows model training off before the first
  real-data session.

## Falsifier

Revisit if any of these happens: a real value is found in a task brief, plan, issue,
commit or PR (move real data outside the repository and add a pre-commit check on
`.github/plans/`); the approval's scope changes or is withdrawn; or the Claude plan type
changes (re-read the data terms before the next real-data session).
