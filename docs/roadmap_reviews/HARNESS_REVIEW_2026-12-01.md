# Dual-harness review — agents, contract files and config (2026-12-01, final)

**Status:** every change below is a **proposal**, with your 1 Dec rulings (D1–D9) and the
new real-data policy applied. Nothing was committed, pushed or written to the GitHub
repo. Reviewed against `learning_journey` @ `d930281`.

| Deliverable | What it holds |
|---|---|
| `harness-final-2026-12-01.patch` | One patch for everything: agent prompts and deltas, `AGENTS.md`, `CLAUDE.md`, `opencode.jsonc`, every OpenCode agent frontmatter, `guard.py`, `.claude/settings.json`, the `/readme` and `/task-brief` bodies, `project-scaffold.mdc`, the ADR renumbering plus ADR-0010 and ADR-0011, roadmap CORRECTION 67, 5 `.github` templates, stub and script citations, the regenerated `.claude/` and `.opencode/` outputs, and this file. It replaces the earlier `harness-agents-review` patch |
| `trackA-claude-settings.json` + `TRACK_A_STEPS.md` | Track A's new `.claude/settings.json` and the steps to retire the September tripwire |

---

## 1. Summary

1. **The Nov 30 rules/commands patch landed exactly** (commit `addf065`, same 21 files and
   line counts). Your later generator and routing commits are in too (§3).
2. **New data boundary (CORRECTION 67 · ADR-0010).** Claude models may read real data,
   read-only, with Daybright's approval; OpenCode Go models get code and synthetic data
   only. Claude Code plans and reviews; OpenCode executes. The Claude side gets
   transcript-sharing switched off and a "model training off" precondition; the OpenCode
   side gets `read`, shell and edit denies on the real-data directories (§2).
3. **D1 models applied.** `build` and `build-gated` → GLM-5.3, `build-hard` → Kimi K3.1
   Pro (Moonshot's newest, 23 Oct 2026), `security-auditor` → MiniMax M3. All three are
   0-day rows on the Go privacy table. ⚠️ GLM-5.3 and Kimi share the $15 tier, so build
   work drains the Go pool about four times faster than on GLM-5.2.
4. **The Claude hook never blocked a write** and stopped `docs-fix` from reading code. Both
   are fixed, and `docs-fix` can no longer write `AGENTS.md` or `CLAUDE.md` (D2) (§4,
   H1–H2).
5. **ADRs renumbered to four digits** (`0001-…` to `0011-…`), with every in-repo
   citation corrected. The stubs had been citing a never-written "ADR-0006"; that decision
   is now ADR-0011 (D4).
6. **Kept by ruling:** the per-table lines in `render_report` (D8), `alwaysApply` on
   `git-workflow` and `architecture-docs` (D5), the `.env.example` deny (D9),
   `eval-guardian` on Kimi (D7), and `cli-patterns` out of OpenCode's global
   instructions (D6).

---

## 2. Rulings applied

| # | Ruling | What changed |
|---|---|---|
| D1 | Auditor on MiniMax M3; `build` + `build-gated` on GLM-5.3; `build-hard` on Kimi K3.1 Pro | `opencode.jsonc` (models, ladder, trial notes, helper note, model names), `.opencode/agents/security-auditor.md` frontmatter. GLM-5.2 stays on `plan-cloud`, the helpers and `learn`, and as the F2 fallback |
| D2 | `docs-fix` never writes `AGENTS.md` / `CLAUDE.md` | OpenCode `docs-fix` frontmatter (4 denies); `guard.py` `DOCS_EXTRA_DENY`; `docs-fix.md` hard limit; `docs-sync.md` routes those proposals to you |
| D3 | Update the roadmap | CORRECTION 67 written in `docs/roadmap.html`: snapshot 1–66 → 1–67, inline annotations on C39 §7, C41 §5 and §7, C42 §7, one Falsification List item. The v9.2 archive is byte-identical |
| D4 | Correct ADR numbers; four-digit file names | 9 files renamed; ADR-0009 heading fixed; old-scheme references corrected inside the ADRs and in 18 stubs, 9 context scripts, 9 command bodies, the scaffold rule, `opencode.jsonc`, the generators, `Makefile`, `.pre-commit-config.yaml` and 3 `getting_started` guides; ADR-0008 marked superseded, ADR-0001 marked amended |
| D5 | Keep `alwaysApply: true` | No change |
| D6 | No global `cli-patterns` | No change — see the note below |
| D7 | `eval-guardian` stays on Kimi | No change |
| D8 | Keep the per-table lines | The code patch is withdrawn. `security-auditor` will still flag `load_market_seed.py:459` (a Rich markup f-string with data), and the docstring and test comment still say "no per-table lines" |
| D9 | Keep the `.env.example` deny | No change |
| — | The projects' code is not proprietary; either model family may read it | `AGENTS.md`: the code row of the who-may-read table names the projects' code, and the project-routing paragraph says it governs run-time data, not who reads the code. The run-time routing rules in `ai-sdk-patterns` and `testing-and-eval` are unchanged |
| — | Real-data policy | `AGENTS.md` (who-may-read table, "real values never travel"), `CLAUDE.md` (real-data session checklist, stop conditions), `guard.py` (real data readable, never writable), `settings.json` (data read denies removed; `env` turns off `/feedback`, the transcript survey and error reports), `opencode.jsonc` + every OpenCode agent (shell denies on any command naming the data directories), `security-auditor` and `pattern-scout` prompts and deltas, `/readme`, `/task-brief`, `project-scaffold.mdc`, ADR-0010, CORRECTION 67, Track A steps |

**D6 — is there another benefit to a global `cli-patterns`?** One: a build session with no
task brief would still see it. Against that, the global list already costs about 87 KB
in every OpenCode session, `cli-patterns` would add about 23 KB, and with Claude Code as
the planner every build should start from a brief. So no change; type
`@.cursor/rules/cli-patterns.mdc` in the rare ad-hoc CLI session.

---

## 3. Part 1 — did the earlier patches land?

| Item (from) | Expected | In the repo | Verdict |
|---|---|---|---|
| Rules + commands, cumulative patch (Nov 30) | 21 files, `2935+ / 358-` | `addf065`, identical stat | ✅ |
| Generated mirrors | `.claude/rules` ×11, `.claude/agents`, `.opencode/agents` | `claude-agents-check`, `claude-rules-check`, `opencode-agents-check` all exit 0 | ✅ |
| F1 full `uuid7().hex` run id | `cli.py` | `cli.py:270` | ✅ |
| F2/F3 scrub in every sink, scrubbed traceback | `logging_setup.py`, `cli.py` | `897de19`, `4150160` | ✅ |
| F4 no Rich markup f-string with data | `load_market_seed.py:459` | still `f"[green]loaded[/] table: {t.table}…"` | kept by ruling D8 |
| F5 one summary line, no per-table lines (D9) | `render_report` + 2 tests | loop kept; test asserts `count("\n") == 3` with the comment "no per-table lines" | kept by ruling D8 |
| `build_claude_rules.py` orphan check + `file=sys.stderr` | — | `2d2b4da` | ✅ |
| `RULES` table + `opencode.jsonc` routing comment | `cli-patterns` → auditor; `provenance` + `dbt-sql` → eval-guardian | `7c62aa4`, `d930281` | ✅ |
| `/review` reads matching rules; `/task-brief` "Rules to Read First" | — | `a9b0c1d`, `6e8a8b2`, template `6e2a608` | ✅ |
| Claude agents Read their rule files | (your choice in that chat) | `ef606ed` for auditor + eval-guardian | ✅ kept, extended to `pattern-scout` and `learn` |
| Next batch: `--frozen` described as a staleness check | 7 template lines | still there | ❌ → fixed here |
| Next batch: `settings.json` `--frozen`, `includeCoAuthoredBy` | — | still there | ❌ → fixed here |
| Next batch: `CLAUDE.md` ADR link `0002-…` | file is `002-…` | still broken | ❌ → fixed here |
| Next batch: `AGENTS.md` rules table, `print()` scope, Hallucination direction, Ollama routing | — | unchanged | ❌ → fixed here |
| Open: D2 `alwaysApply` scope, D5 roadmap correction, D7 `actions/cache@v4.3.0` (Node 20) | — | unchanged | D2 → kept always-on (D5 ruling); D5 → CORRECTION 67; D7 still open |

---

## 4. Defects found (all verified)

**H1 — `guard.py` never checked writes.** `DENY_WRITE` and `WRITE_TOOLS` were defined and
never used. Probe on `d930281` (event JSON piped to the hook):

| Event | Before | After |
|---|---|---|
| Write `data/raw/x.csv` | allowed | **blocked** |
| Edit an ADR | allowed | **blocked** |
| Edit `uv.lock` | allowed | **blocked** |
| docs-fix: Write `docs/roadmap.html` | allowed | **blocked** |
| docs-fix: Write `docs/diagrams/…` | allowed | **blocked** |
| docs-fix: Edit `docs/dbt-docs/index.html` | allowed | **blocked** |
| Write `.github/plans/…` (task brief) | allowed | allowed |
| `git -C . commit` | blocked | blocked |

`settings.json` still denied most of these, so a second layer existed; but `CLAUDE.md`
said the hook blocked writes, and the hook is the layer that holds under
`bypassPermissions`.

**H2 — `guard.py docs-only` stopped `docs-fix` from reading code.** The allow-list was
applied to every tool, so `Read foundations/src/…/cli.py` exited 2. Step 1 of `docs-fix`
is "compare the docs against the code". The allow-list now applies to writes only.

**H3 — `settings.json` rules that never match.** Claude Code checks file permissions
against `Read(path)` and `Edit(path)` rules only; a `Write(path)` rule is accepted and
never matched. The `Write(.github/plans/**)` **allow** was dead (plan writes prompted),
and five `Write(...)` denies were dead (their `Edit(...)` twins covered them). `./data/…`
matched only at the start directory, while `guard.py` used `**/data/…`.

**H4 — `docs-sync` would report every generated rule as drift.** It said `.claude/rules`
files "import the `.mdc` files" and that inline prose is Stale. They are generated full
copies by design (ADR-0009: `.claude/rules/` does not expand `@path`). Following that
advice would have emptied Claude's rules.

**H5 — `eval-guardian` contradicted the rule inlined above it.** OpenCode's copy carries
`testing-and-eval.mdc` *and* the old body in one prompt. The body said AFC/Crucible must
use a local judge (the rule and AFC §6.7 say: follow the scope's recorded Gemini judge in
a synthetic repo), listed Hallucination `< 0.15` without the DeepEval 4.3 direction flip,
and had no PostCheck, ML/backtest or dbt data-quality gates. `/eval` already had the
correct text; the agent now matches it.

**H6 — Claude's `learn` style never loaded `learning-mode.mdc`.** `build_claude_rules.py`
excludes it with the comment "consumed by the learn output style", but
`build_claude_agents.py` never inlines it. OpenCode's `learn` gets 19 KB of it; Claude's
got none. The Claude delta now Reads it, and the misleading comment is corrected.

**H7 — OpenCode `docs-fix` could edit `docs/roadmap.html`.** `docs/*` is allowed and `*`
crosses `/`, so the protected roadmap and the generated dbt docs site were writable.
Explicit denies added after the allows.

**H8 — GLM-5.2's retention is no longer documented.** On 1 Dec 2026 the Go docs privacy
table lists GLM-5.3-Flash and GLM-5.3 at 0 days, but not GLM-5.2; `glm-5.2` is still in
`/inference/go/v1/models`. The auditor's frontmatter and delta claimed "0-day retention".
Resolved by ruling D1: the auditor moves to MiniMax M3.

**H9 — Local-path statements were wrong in both harnesses.** OpenCode's local models were
removed (Nov 2026), yet `AGENTS.md` and `CLAUDE.md` still routed regulated work to
"OpenCode + local Ollama". And Claude Code *can* reach a local model (Ollama ≥ 0.14 speaks
the Anthropic Messages API via `ANTHROPIC_BASE_URL`); it just isn't used here. Under
CORRECTION 67 the harness-neutral rules (never quote a real value; real data in a public
repo is 🔴) sit in the shared bodies, and each harness's read rights sit in its delta.

**H10 — OpenCode's build agents were looser than Claude's hook.** `git -C . commit`
passed `git commit *` (Claude normalises it), `gh pr create|merge` and
`git reset --hard` only asked, the builders could edit `roadmap.html`, `uv.lock` and
`data/raw/`, and `.env` reads only asked. Added as hard stops in `build`, `build-hard`
and `build-gated` (identical lists, so the trial still varies only the model), plus
global `read` denies.

**H11 — Stale references.** `opencode.jsonc` cited ADR-0002 for plan-artifact ownership
(now ADR-0004) and ADR-0003 for the shell trust boundary (now ADR-0005), and a trial doc
that doesn't exist (`dual_harness_workflow.md` → `dual_harness_steps.md`). `guard.py`
cited `make claude-verify`, which doesn't exist. The 18 command stubs cite
`scripts/tests/test_command_templates.py`, which doesn't exist either (D4).

**H12 — `CLAUDE.md` permission posture was out of date.** Since Claude Code v2.1.283 Auto
is the starting mode on every plan, not only Pro/Max/Team, and the VS Code extension never
reads the project's `.claude/settings.json` for its starting mode.

---

## 5. Still open

- **ADR-0002 drift.** It still puts `docs-sync` and `docs-fix` on Haiku and has the skills
  inherit; the files say Sonnet and set models per skill. An amending record is owed.
- **Track A** is not changed by this patch — follow `TRACK_A_STEPS.md`.
- The 18 command stubs cite `scripts/tests/test_command_templates.py`, which doesn't
  exist; either write the test or drop the citation.
- **Not propagated:** scope documents, the `getting_started/agentic-worklow/` guides
  (beyond ADR numbers), activation plans.
- Carried over: `actions/cache@v4.3.0` (Node 20) bump; the ADR-0005 re-verification and
  the V2 `subagent` isolation check on OpenCode 2.x.

---

## 6. How to apply

```bash
cd ~/path/to/learning_journey
git switch main && git pull && git status          # clean, HEAD d930281
git switch -c chore/NN-harness-data-boundary
git apply --check ~/Downloads/harness-final-2026-12-01.patch
git apply --index ~/Downloads/harness-final-2026-12-01.patch
make claude-agents-check claude-rules-check opencode-agents-check
git diff --cached --stat | tail -1
```

You should see three "up to date" lines and `96 files changed, 1866 insertions(+), 615 deletions(-)`.

Before the first real-data session, also check `claude.ai/settings/data-privacy-controls`
(model training off).

---

## 7. Limits

- OpenCode 2.x isn't on npm (the `opencode-ai` package's latest is 1.19.6; 2.x ships via
  the curl installer), so `opencode.jsonc` and the frontmatter were checked with a JSONC
  parser and a YAML parser and against the permission docs, not with the binary. In
  OpenCode, confirm once: `git -C . commit` from `build` is denied; opening `.env` or a
  file under `data/raw/` is denied from any agent.
- Path and shell denies can't see inside a recursive `grep` from the repo root or the
  output of a pipeline run. In a tree that holds real data, run anything that reads it
  yourself.
- The GLM-5.3 and Kimi allowance figures are the 18 Nov estimates in `opencode.jsonc`; the
  Go docs no longer publish per-model numbers (the Console does).

## Sources

- Claude Code: [data usage](https://code.claude.com/docs/en/data-usage.md),
  [subagents](https://code.claude.com/docs/en/sub-agents),
  [permission modes](https://code.claude.com/docs/en/permission-modes),
  [permissions](https://code.claude.com/docs/en/permissions.md),
  [settings](https://code.claude.com/docs/en/settings),
  [memory / AGENTS.md](https://code.claude.com/docs/en/memory)
- [Anthropic — updates to the consumer terms](https://www.anthropic.com/news/updates-to-our-consumer-terms)
- OpenCode: [Go (privacy table)](https://opencode.ai/docs/go),
  [Go models endpoint](https://opencode.ai/inference/go/v1/models),
  [permissions](https://opencode.ai/docs/permissions),
  [migrating from V1](https://opencode.ai/docs/migrate-v1)
- [Moonshot Kimi K3.1 Pro release](https://unite.ai/moonshot-ai-releases-kimi-k3-1-pro-first-model-in-new-k3-1-series)
- [Ollama — Anthropic API compatibility](https://docs.ollama.com/api/anthropic-compatibility)
