@AGENTS.md

## Claude Code — harness-specific addenda

`AGENTS.md` above is the single behavioural contract, shared verbatim with OpenCode.
Everything below applies **only** to Claude Code and does not duplicate it.

### Provider reality — read this before starting a session

This repo runs Claude Code on **Anthropic's API**. A local path does exist — Claude Code
can point `ANTHROPIC_BASE_URL` at Ollama ≥ 0.14, which speaks the Anthropic Messages
API — but it is **not used**: the local Qwen models failed the planning-fitness test
(ADR-0008, C41 §7) and were removed in Nov 2026. The projects' code has its own rule at
run time — real data to the Claude API or Azure OpenAI only (CORRECTION 68 · ADR-0012) —
enforced by each project's `settings.data_class`, not by either *harness*.

**Claude Code is the only harness approved to read real data** (CORRECTION 67 ·
ADR-0010, with Daybright's approval). It plans and reviews; OpenCode executes, on code
and synthetic data only. See the table in `AGENTS.md` → *Privacy & model routing*.

**Before a session that reads real data** (Track A, the proprietary 1099 / DataVault
repo):

1. **Model training is off** at `claude.ai/settings/data-privacy-controls`. On a
   consumer plan (Free, Pro, Max, Ultra) that setting decides whether Anthropic trains
   on the session and keeps it for 5 years, or keeps it 30 days. Check it before the
   first real-data session and after any plan change.
2. **Transcript sharing is off.** `.claude/settings.json` sets
   `DISABLE_FEEDBACK_COMMAND`, `CLAUDE_CODE_DISABLE_FEEDBACK_SURVEY` and
   `DISABLE_ERROR_REPORTING`. Never use `/feedback`, `/bug` or `/share` in that repo.
3. **Local transcripts hold what you read.** Claude Code keeps session transcripts in
   plaintext under `~/.claude/projects/` for 30 days (`cleanupPeriodDays`); treat that
   folder like the data itself.
4. **Read, never write.** `guard.py` and `settings.json` block every write under
   `data/raw|processed|outputs`.
5. **Report shapes, not values.** Findings cite `file:line`, field names and rules;
   identifiers are masked (`***-**-1234`). A task brief written for OpenCode carries
   no real values at all — OpenCode reads it.

**Stop conditions (binding, additive to the AGENTS.md set):**

- If a real value is about to land in a brief, plan, issue, commit message, PR, test
  fixture or any file OpenCode reads, **stop and say so**.
- Public flagship repos stay **synthetic-data-only** (CORRECTION 41 §3). Real data found
  in one — or staged for Git anywhere — is a 🔴 finding, not something to review.
- If the approval's scope is unclear for a task (a new data source, a new kind of
  record, a different plan type), stop and ask rather than assume it is covered.

### Permission posture — do not rely on the default

Since Claude Code v2.1.283, **Auto** is the built-in starting mode for interactive
terminal and VS Code sessions on every plan: a classifier reviews actions instead of
asking. That is incompatible with the no-vibe-coding invariant.

- `.claude/settings.json` pins `permissions.defaultMode: "plan"` for the terminal, and
  removes Auto and bypass from the mode cycle (`disableAutoMode`,
  `disableBypassPermissionsMode`).
- **The VS Code extension never reads the project's `.claude/settings.json` for its
  starting mode.** Set `"claudeCode.initialPermissionMode": "plan"` in your VS Code
  *User* settings (it does not accept `auto`).
- Leave `allowDangerouslySkipPermissions` at `false`. Permanently.
- Plan → review → Manual is the loop. `Edit automatically` and `Auto` are not used
  in this repo.
- **Switch to Manual before `/task-brief`.** It saves the brief to `.github/plans/`, and
  plan mode refuses every write, whatever `settings.json` allows.

### Where enforcement actually lives

A rule written here is **context, not configuration** — Claude reads it and tries to
follow it. Anything that must not happen is enforced in `.claude/hooks/guard.py`
(PreToolUse), which fires before any permission-mode check and holds even under
`bypassPermissions`. That is the harness-level restatement of CORRECTION 39 §11:
a prohibition in a prompt is persuasion; a hook is architecture.

`guard.py` blocks (the tables at the top of the file are the full list):

- **Commands:** `git commit` · `push` · `reset --hard` · `rebase` · `cherry-pick` ·
  `tag` · `clean -fd` · `filter-branch` · `gh pr create|merge` · `gh issue create` ·
  `gh release create` · `sudo` · `rm -rf` · `pip install` · `black`. It normalises
  `git -C <path>` and `git -c k=v` first — the documented bypass.
- **Reads:** `.env*` (`.env.example` included), credential and key files,
  `roadmap.html`. Real data is readable (CORRECTION 67).
- **Writes:** the read paths above, plus real data (`data/raw|processed|outputs`),
  `docs/adr/**`, `architecture.dsl`, `docs/diagrams/**`, `docs/dbt-docs/**` and
  `uv.lock`.
- **`guard.py docs-only`** (the `docs-fix` subagent's own hook) also limits writes to
  `*.md`, `*.mdx` and `docs/**`, never `.github/`, `.opencode/`, `.cursor/`,
  `.claude/`, `AGENTS.md` or `CLAUDE.md`. Reads stay open, so the agent can compare docs
  with code.

`settings.json` repeats the read and edit denies; Claude Code applies them to `cat`,
`head`, `sed` and redirects as well as to its file tools. A `Write(path)` rule never
matches — only `Read(path)` and `Edit(path)` rules do — so the file uses `Edit(...)`.

### Rules inside subagents and skills

`.claude/rules/*.md` are links to `.github/docs/prompts/rules/` (ADR-0016): edit the source,
there is nothing to regenerate. A rule loads only when the agent **opens** a file that its
`paths:` match, so some work has to Read its rules by hand:

- **A plan** can start before any file is open. Read the matching rules first (the table in
  `AGENTS.md`).
- **An audit of a `git diff`** may open none of the files. `security-auditor`,
  `eval-guardian` and `pattern-scout` Read their rules at the start (see their
  `*.claude-delta.md`), and `/review` Reads the rules whose `paths:` match the changed files.
- **The `learn` style** Reads `.github/docs/prompts/rules/learning-mode.md`, which has no link.

`/review`, `/test`, `/commit-msg`, `/pr-prep`, `/readme` and `/draft-issue` run on the
`standards-reviewer` agent. Never point a command at the built-in `Plan` or `Explore`: they
start without `AGENTS.md` and without this file (ADR-0015).

### Session hygiene

- **Start on a clean tree.** Carried over from CORRECTION 39 §6: `git diff` review is
  the gate, and it stops being trustworthy the moment agent edits mix with your own
  uncommitted work.
- `/usage` breaks consumption down per skill, subagent and MCP server. Forked skills
  and subagents each get their own context window, so a subagent-heavy session costs
  materially more of the same subscription window that claude.ai chat draws on.
- If a rule is not being honoured, check that it loaded. Under a file read, Claude Code
  prints `Loaded .github/docs/prompts/rules/<rule>.md`. `/memory` and `/context` list only the
  files that load at the start, never a path-scoped rule.

### Models

Each command sets its `model:` and `effort:` in `.claude/skills/<name>/SKILL.md`, and each
agent in the `AGENTS` table of `scripts/build_claude_agents.py`. There is no list here, because
the last one drifted. [ADR-0002](docs/adr/0002-claude-code-model-ladder.md) holds the
reasoning; several models have changed since, so it still needs an amending record.
