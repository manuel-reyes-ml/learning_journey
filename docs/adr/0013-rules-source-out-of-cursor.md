# ADR-0013 — Rule sources move from `.cursor/rules/` to `.github/docs/prompts/rules/`; Cursor is retired

- **Status:** Accepted (2026-12-04)
- **Date:** 2026-12-04
- **Deciders:** Manuel Reyes
- **Amends:** ADR-0001 §3 and §11 (the `.cursor/rules/*.mdc` layer "retained") · ADR-0009
  (the source path; the generation mechanism is unchanged)
- **Related:** ADR-0003 (command context loading), ADR-0010 (harness data boundary) ·
  roadmap CORRECTION 69

## Context

Manuel works in VS Code now and no longer uses Cursor (December 2026). CORRECTION 40 kept
Cursor as the editor and the host of OpenCode's terminal after it stopped being an agentic
tool; that role has ended. Claude Code runs in VS Code, and OpenCode runs in VS Code's
integrated terminal.

The folder named after Cursor was still the canonical source of every rule, for five
consumers:

| Consumer | What it reads |
|---|---|
| `scripts/build_claude_rules.py` | every rule except `learning-mode` → `.claude/rules/*.md` (ADR-0009) |
| `scripts/build_opencode_agents.py` | the specialist rules, inlined into agent bodies (ADR-0001 §14) |
| `opencode.jsonc` → `instructions` | `python-core`, `observability`, `project-scaffold`, loaded in every session |
| the Claude `learn` output style | `learning-mode`, read at session start |
| `/review` | the rules whose globs match the changed files |

None of the tools in use reads `.cursor/rules/` on its own. VS Code's custom-instructions
documentation lists `.github/instructions/` (Copilot, `applyTo`) and `.claude/rules/`
(Claude, `paths`) and never mentions `.cursor/rules/` (checked 2026-12-03). Claude Code
does not load Cursor rules either; that is why ADR-0009 generates `.claude/rules/`.

The rest of `.cursor/` was already dead: `.cursor/commands/` (nine files, last changed in
August and September 2026) had been replaced by the shared bodies in
`.github/docs/prompts/commands/` and the per-harness wrappers (ADR-0003, ADR-0011), and
`.cursor/hooks.json` with `hooks/format.sh` ran only inside Cursor — and called `black`,
which is not in the toolchain (`ruff format` is).

Cursor's own rule format has also been moving: in early 2026 its documentation described a
folder-per-rule `RULE.md` layout while users reported that only `.mdc` files were detected.
A source kept in a vendor's folder and format inherits that vendor's changes.

## Decision

1. **The twelve rule files move to `.github/docs/prompts/rules/<name>.md`** with `git mv`,
   so `git log --follow` keeps their history. Bodies are unchanged except for path and
   file-name references; the extension changes from `.mdc` to `.md`. They sit beside the
   shared agent and command bodies: one tree holds everything the agents are told.
2. **The frontmatter keeps its field names** — `description`, `globs`, `alwaysApply`. They
   are this repo's own schema now: `build_claude_rules.py` reads them and
   `build_opencode_agents.py` strips them. No parser change.
3. **Every consumer is repointed:** both generators (`SOURCE_DIR`, `RULES_DIR`, `*.md`),
   the three `instructions` paths in `opencode.jsonc`, the `files:` filters of the
   `claude-rules-check` and `opencode-agents-check` hooks, the `learn` Claude delta,
   `/review`, `docs-sync`, `pattern-scout`, `AGENTS.md`, `CLAUDE.md`, the templates and
   the flagship checklist. The generated files are rebuilt with `make harness-gen`.
4. **The Cursor-only files are deleted:** `.cursor/commands/`, `.cursor/hooks.json` and
   `.cursor/hooks/`. Git history keeps them.
5. **`.cursor/` is gitignored** in this repo and in the flagship templates
   (`project-scaffold.md`, `git-workflow.md`), so an editor or an old checkout cannot
   bring it back into a commit.
6. **The retired location is guarded.** Because `.cursor/` is ignored, a rule edited there
   out of habit would never be committed or rebuilt. `build_claude_rules.py` therefore
   exits 1, in every mode including `--check`, while any `.cursor/rules/*.mdc` exists.
7. **Format-on-edit moves to OpenCode.** `opencode.jsonc` → `formatter` turns off the
   built-ins that could touch this repo (`ruff`, `uv`, `shfmt`, `prettier`, `biome`,
   `oxfmt`) and adds one custom formatter, `scripts/format_on_edit.py`, which runs the
   commit's own `ruff-format` hook on the edited file (`pre-commit run ruff-format
   --files`). Ruff's version and the file scope therefore come from
   `.pre-commit-config.yaml`, the same as the commit gate. It formats only; `ruff check
   --fix` stays at commit time, because mid-task it can delete an import the agent added
   but has not used yet. OpenCode reformats the whole file rather than the edited lines
   (opencode#14450); that is safe because every file inside the hook's scope is already
   formatted and files outside it are skipped.
8. **Write protection is unchanged.** `docs-fix` already may not write `.github/**` — in
   `guard.py docs-only` and in its OpenCode permissions — so the rules keep the protection
   they had. The existing `.cursor` denies stay as defence in depth.

## Alternatives considered

**Keep `.cursor/rules/` as the source.** Rejected: no tool in use reads it, the name
misstates what the folder is, and it rules out ignoring `.cursor/`.

**Make `.claude/rules/` the source and drop `build_claude_rules.py`.** One generator fewer,
and VS Code reads that folder too. Rejected: OpenCode's rules would live in Claude's
folder, against the layout ADR-0001 and ADR-0003 set (shared bodies in
`.github/docs/prompts/`, harness specifics only in wrappers); `learning-mode` has no
globs, so it would load into every Claude session unless kept elsewhere; and ADR-0009's
design would be inverted. **Falsifier:** revisit if OpenCode leaves the harness.

**`.github/instructions/*.instructions.md` (VS Code Copilot's format, `applyTo:`).**
Rejected: it makes Copilot a third consumer that no one uses here, and VS Code would load
both these files and `.claude/rules/` if Copilot chat were opened — the same rules twice.
**Falsifier:** if Copilot becomes a harness, generate `.github/instructions/` as a third
output from this source.

**A new top-level folder such as `.ai/rules/`.** Rejected: `docs-fix` may edit any `*.md`
outside its hard denies, so a new folder would need new deny rules in both harnesses;
`.github/` is already denied in both.

## Consequences

**Positive.** The source no longer depends on a tool that is not used; prompts, commands
and rules share one tree; `.cursor/` is gone from the repository; the rules keep their
write protection; no parser or permission change was needed.

**Negative — accepted.**
- The 17 scope documents in `data-portfolio` still cite `.cursor/` 57 times, 37 of them
  `.cursor/rules/`. They are owed a separate patch in that repository.
- Historical records keep the paths they were written with: ADRs 0001–0012, the roadmap's
  corrections, `docs/roadmap_reviews/`, the activation plans and the `getting_started/`
  guides. Read `.cursor/rules/<name>.mdc` there as `.github/docs/prompts/rules/<name>.md`.
- `1099_reconciliation_pipeline` still has a `.cursorignore`; it goes with that repo's
  Track B migration.
- Format-on-edit adds about a second per Python edit (`uv run` + pre-commit start-up), and
  OpenCode may not show the agent the reformatted text; its edit tool's fallback matchers
  usually absorb whitespace-only differences, and a failed match makes the agent re-read.
- Claude Code gets no format-on-edit: it plans and reviews, and Python it writes is
  formatted at commit time by the same hook.

## Verification

- `make harness-check` passes; `python3 scripts/build_claude_rules.py --list` maps eleven
  sources from `.github/docs/prompts/rules/`.
- `git log --follow .github/docs/prompts/rules/python-core.md` shows commits from before
  the move.
- With any `.cursor/rules/*.mdc` present, `python3 scripts/build_claude_rules.py --check`
  exits 1 and names the file.
- Outside `docs/`, `getting_started/` and the deny lists, a search for `.cursor/rules`
  finds only the guard in `build_claude_rules.py` and its docstring's probe history.
- `uv run pytest scripts/tests/test_format_on_edit.py` passes; `python3
  scripts/format_on_edit.py <abs path>` reformats an unformatted file under `scripts/` and
  leaves one under `courses/python_for_everybody/` untouched.
- Manual, once: in OpenCode, have the `build` agent write `x=[1,2 ,3]` verbatim to a probe
  file under `scripts/`; the file on disk reads `x = [1, 2, 3]`, and `uv run pre-commit run
  ruff-format --files <probe>` then reports Passed.
- Manual, once: in OpenCode, ask the `build` agent to quote the first heading of
  `python-core` without reading a file — it answers only if `instructions` loaded the new
  path. In Claude Code, open a `.py` file and confirm `/memory` lists
  `.claude/rules/python-core.md`.

## Falsifier

If Cursor, or any editor that reads only its own folder, returns as a harness, generate its
files from `.github/docs/prompts/rules/` as one more output — never move the source back.
