<!-- GENERATED FILE — DO NOT EDIT.
     Body:    .github/docs/prompts/rules/git-workflow.md
     Scoping: the `globs:` field in that file
     Rebuild: make claude-rules

     `.claude/rules/` does not expand @path imports (ADR-0009), so this file
     carries a full copy of the rule body rather than a pointer to it.
-->

# Git Workflow & Collaboration Standards

> Reference detail for professional Git workflow. **The binding rules — never
> `git commit` / `git push`, branch naming, Conventional Commits, and the commit
> gate checklist — live in `AGENTS.md`** and apply in every session regardless of
> which file is open. This file is the depth behind them.
>
> CI pipeline configuration lives in `project-scaffold.md`.
> Reviewed Nov 2026: rulesets, `!` breaking-change syntax, the label single source,
> `(human)` marks on history-rewriting commands, `.gitignore` additions.

---

## 🎯 Workflow Philosophy

1. **Every commit tells a story** — Someone should understand the "why" from history
2. **Branches are cheap** — Use them liberally, delete when merged
3. **PRs are documentation** — Future you will thank present you
4. **Never commit broken code to main** — main should always be deployable
5. **Review is a feature, not overhead** — Catches bugs AND spreads knowledge

---

## 🌿 Branch Strategy

### Branch Naming Convention
```
<type>/<issue-number>-<short-description>
```

| Type | When to Use | Example |
|------|-------------|---------|
| `feature/` | New functionality | `feature/42-add-user-export` |
| `bugfix/` | Fixing a bug | `bugfix/57-null-pointer-crash` |
| `hotfix/` | Urgent production fix | `hotfix/99-security-patch` |
| `refactor/` | Code improvement (no behavior change) | `refactor/33-extract-validators` |
| `docs/` | Documentation only | `docs/15-api-reference` |
| `test/` | Adding/updating tests | `test/28-edge-case-coverage` |
| `chore/` | Maintenance tasks | `chore/12-update-dependencies` |

### Branch Lifecycle
```bash
# Create branch from latest main
git checkout main
git pull origin main
git checkout -b feature/42-add-user-export

# Work, then stage. I run `git commit` and `git push` manually — agents never do.
git add -p
# (human) git commit -m "feat(export): add CSV export endpoint"
# (human) git push -u origin feature/42-add-user-export

# After PR merged, clean up
git checkout main
git pull origin main
git branch -d feature/42-add-user-export  # Delete local
```

### Protected Branch Rules
- **main**: require PR, require passing CI (lint · types · tests · **eval gate**),
  no direct pushes
- Configure it as a **repository ruleset** (Settings → Rules → Rulesets), GitHub's current
  mechanism; classic branch protection still works. Ruleset: target `main` · require a pull
  request (0 approvals is honest for a solo repo) · require status checks (`quality`) ·
  block force pushes · block deletion · require linear history if you rebase-merge.
- The eval gate is merge-blocking — see `testing-and-eval.md`

---

## 📝 Commit Message Convention

### Format
```
<type>(<scope>): <subject>

[optional body]

[optional footer]
```

### Types
| Type | Description | Example |
|------|-------------|---------|
| `feat` | New feature | `feat(api): add user authentication` |
| `fix` | Bug fix | `fix(parser): handle empty input gracefully` |
| `refactor` | Code change (no behavior change) | `refactor(utils): extract validation logic` |
| `docs` | Documentation only | `docs(readme): add installation steps` |
| `test` | Adding/updating tests | `test(auth): add login edge cases` |
| `build` | Build system & dependencies — `pyproject.toml`, `uv.lock`, Dockerfile, hook pins | `build(deps): upgrade polars to 1.24` |
| `chore` | Maintenance that fits no other type | `chore(templates): update issue template labels` |
| `style` | Formatting (no code change) | `style(format): apply ruff format` |
| `perf` | Performance improvement | `perf(query): add index for faster lookup` |
| `ci` | CI/CD changes | `ci(actions): install with uv sync --locked` |
| `revert` | Reverting an earlier commit | `revert: feat(export): add CSV export endpoint` |

> This list mirrors the `conventional-pre-commit` hook's defaults — a type outside it is
> rejected at commit time (see [`PRE_COMMIT_GUIDE.md` §7](../../docs/guides/PRE_COMMIT_GUIDE.md#7-conventional-commits)).
> Dependency changes are **`build(deps)`**, hook-pin refreshes **`build(hooks)`** — never
> `chore(deps)`.

> `style` means `ruff format` / `ruff check --fix`. **Black is retired** — never
> reference it in a commit message, a hook, or a Makefile target.

### Scope
The scope is the module/area affected:
```
feat(engine-a): add reconciliation matching
fix(export): correct column alignment
docs(adr): record structlog ProcessorFormatter decision
test(validators): add null input tests
```

### Subject Rules
- Imperative mood: "add feature" not "added feature"
- No period at the end
- Maximum 72 characters
- Start lowercase

### Good vs Bad Commits
```bash
# ✅ Good commits
feat(auth): add JWT token validation
fix(parser): handle unicode characters in names
refactor(config): move env reads into pydantic-settings
docs(readme): restructure to production/cost/architecture
test(api): add integration tests for user endpoints

# ❌ Bad commits
fixed stuff
WIP
updates
asdfasdf
final final FINAL version
```

### Commit Body (When Needed)
```
fix(reconciliation): handle missing dates in source data

Previously, records with null dates would cause the entire
batch to fail. Now we:
- Skip records with missing dates
- Log warnings for manual review
- Continue processing valid records

This affects a small minority of records in production.

Closes #123
```

> Keep production figures out of commit messages on regulated systems — the
> deposition test applies to git history too. See `architecture-docs.md`.

### Footer References
```
Closes #123          # Automatically closes issue when merged
Fixes #123           # Same as Closes
Refs #123            # References without closing
Co-authored-by: Name <email>  # Credit collaborators
BREAKING CHANGE: description  # For major version bumps
```

A breaking change can also be flagged in the header with `!` — `feat(api)!: drop v1 route`
— which `conventional-pre-commit` accepts. Use both the `!` and the footer when the change
needs explaining.

---

## 🔄 Pull Request Standards

### PR Title Format
```
<type>(<scope>): <description that shows the outcome>
```

**Examples:**
```
feat(export): add CSV export removing a recurring manual step
fix(validation): resolve data-loss path in the reconciliation branch
refactor(pipeline): cut batch runtime against the prior baseline
```

### PR Description Template

**Single source: [`.github/pull_request_template.md`](../../.github/pull_request_template.md).**
GitHub auto-populates it on every PR — do not maintain a second copy here, and do not
paste a hand-written structure over it.

It covers: Objective · Scope (in/out) · What changed · **Architecture & decisions**
(ADR where an alternative was rejected · `architecture.dsl` updated · diagrams
regenerated via `make diagrams` · README ①②③ still accurate) · Acceptance Criteria ·
Validation (uv-native commands + the blocking eval gate) · Reproducibility ·
Security & data hygiene · Risks · Reviewer Notes · Linking — plus the four capability
packs (DE / ML / LLM-RAG / Agentic).

**Fill the core always; tick and expand only the packs this change touches, and delete
the rest.** The packs ticked here must match the linked Issue and the task brief.

### PR Size Guidelines
| Size | Lines Changed | Review Time | Recommendation |
|------|---------------|-------------|----------------|
| Small | 1-100 | 15 min | ✅ Ideal |
| Medium | 100-400 | 30-60 min | ✅ Acceptable |
| Large | 400-1000 | 1-2 hours | ⚠️ Consider splitting |
| Huge | 1000+ | Half day+ | ❌ Split into smaller PRs |

### When to Split PRs
- Refactoring + new feature → 2 PRs (refactor first)
- Multiple unrelated changes → Separate PRs
- Large feature → Feature flags or incremental PRs

---

## 🔍 Code Review Guidelines

### Reviewer Checklist
- [ ] Code solves the stated problem
- [ ] Logic is correct and handles edge cases
- [ ] Code is readable and maintainable
- [ ] Tests are meaningful (not just for coverage)
- [ ] No security vulnerabilities introduced
- [ ] Performance is acceptable
- [ ] Documentation and ADRs updated

### Review Comment Prefixes
| Prefix | Meaning | Action Required |
|--------|---------|-----------------|
| `[blocking]` | Must fix before merge | Yes |
| `[suggestion]` | Nice to have improvement | Optional |
| `[question]` | Need clarification | Response needed |
| `[nit]` | Minor style/preference | Optional |
| `[praise]` | Positive feedback | None |

**Examples:**
```
[blocking] This will throw an exception if `user` is None.

[suggestion] Consider using a dictionary comprehension here for readability.

[question] Why did we choose to cache this value? Seems like it could get stale.

[nit] Prefer `is None` over `== None`.

[praise] Great test coverage on the edge cases!
```

### As an Author
- Respond to all comments before requesting re-review
- Mark resolved conversations after fixing
- Ask for clarification if feedback is unclear

---

## 🏷️ Issue and Label Standards

### Issue Title Format
```
[<area>] <concise outcome>
```

The bracket names the **area** the work touches; the **type** lives in the `type:` label,
so the title never repeats it. Write the outcome, not the activity. This is the form
`.github/ISSUE_TEMPLATE/task.md` and `/draft-issue` produce. (The PR title is different: a
Conventional Commit, `type(scope): summary`, because it becomes the squash-merge commit.)

**Examples:**
```
[ingest] Reject an empty CSV with a clear error instead of crashing
[export] Export reconciliation results to PDF
[validation] Move the rule checks into their own module
[docs] Record the retrieval-strategy decision as an ADR
```

### Essential Labels

> **Single source for agents: `.github/docs/project_labels.md`**, regenerated by `/labels`.
> `/draft-issue` and `/pr-prep` may suggest **only** labels found there. The list below is
> the *baseline taxonomy* `setup-labels.sh` should create in every repo. ⚠️ Nov 2026: the
> `learning_journey` reference is missing `type: chore`, `priority: P3`, `status: *` and
> `complexity: *` from this baseline, so agents can't suggest those yet. Re-run `/labels`
> after aligning the script.

```bash
# Types
type: feature       # New functionality
type: bug           # Defect or incorrect behavior
type: docs          # Documentation updates
type: test          # Tests / coverage
type: refactor      # Refactor without behavior change
type: chore         # Maintenance tasks

# Priority
priority: P0        # Urgent / blocking
priority: P1        # High priority
priority: P2        # Normal priority
priority: P3        # Low priority / nice to have

# Status
status: in-progress # Currently being worked on
status: blocked     # Waiting on something
status: needs-review # Ready for review

# Complexity
complexity: small   # < 1 day effort
complexity: medium  # 1-3 days effort
complexity: large   # > 3 days effort
```

---

## 🚀 Release & Versioning

### Semantic Versioning (SemVer)
```
MAJOR.MINOR.PATCH

1.0.0 → 1.0.1  (PATCH: bug fix, no API change)
1.0.1 → 1.1.0  (MINOR: new feature, backward compatible)
1.1.0 → 2.0.0  (MAJOR: breaking change)
```

### Changelog Format (CHANGELOG.md)
```markdown
# Changelog

## [1.2.0] - 2026-02-03

### Added
- New CSV export feature (#42)
- Support for custom date formats (#45)

### Changed
- Improved error messages for validation failures

### Fixed
- Resolved memory leak in large file processing (#50)

### Deprecated
- `old_function()` - use `new_function()` instead

### Removed
- Legacy XML export (deprecated in 1.0.0)

### Security
- Updated dependencies to patch CVE-2026-1234
```

---

## 🛡️ Safety Rules

### Never Commit
- [ ] Passwords, API keys, secrets
- [ ] `.env` files with real credentials
- [ ] Production data, participant data, or PII
- [ ] Large binary files (use Git LFS if needed)
- [ ] IDE-specific files (`.idea/`, `.vscode/` settings)
- [ ] OS-specific files (`.DS_Store`, `Thumbs.db`)

**Always commit:** `uv.lock`, `AGENTS.md`, `.github/docs/prompts/rules/`, `docs/adr/`,
`architecture.dsl`, `data/synthetic/`.

### .gitignore Essentials
```gitignore
# Secrets
.env
.env.*
!.env.example
*.pem
secrets/

# Python
__pycache__/
*.py[cod]
.venv/
venv/
*.egg-info/
dist/
build/
.ruff_cache/
.pytest_cache/
.mypy_cache/
.coverage
htmlcov/
# DeepEval's local state (telemetry id, cache). Comments stay on their own line:
# git treats a trailing "# ..." as part of the pattern.
.deepeval/

# IDE
.idea/
.vscode/
.cursor/
*.swp

# OS
.DS_Store
Thumbs.db

# Data — synthetic demo data IS committed; real data never is
data/raw/
data/processed/
data/outputs/
!data/synthetic/

# Logs — disposable — evidence lives in runs/ (provenance.md)
logs/
*.log

# Run provenance — scratch runs stay local; publish one on purpose:
#   git add -f runs/<run_id>/
runs/*
!runs/.gitkeep

# Content-addressed caches — rebuildable; a published run's cache is a release asset
.cache/

# Reports
reports/*.pdf
```

> The whitelist is `!data/synthetic/`, matching the directory in the project tree
> (`project-scaffold.md`). There is no `data/sample/` directory in this standard.

---

## 📋 Git Commands Cheat Sheet

### Daily Workflow
```bash
# Start work
git checkout main && git pull
git checkout -b feature/123-description

# Save progress
git add -p                    # Interactive staging (review each change)
git status && git diff --staged
# (human) git commit -m "feat: description"
# (human) git push -u origin HEAD

# Update branch with main
git fetch origin
git rebase origin/main        # Preferred: linear history
# OR
git merge origin/main         # Alternative: merge commit

# Before PR
git log --oneline main..HEAD  # Review your commits
git diff main...HEAD          # Review all changes
```

### Fixing Mistakes
Every command in this block rewrites history or creates a commit. **They are mine to
run, never an agent's** (`guard.py` blocks `git commit` and `git reset --hard`). An agent
may *suggest* one and explain it, nothing more.
```bash
# (human) Amend last commit (before push)
git commit --amend -m "New message"

# (human) Undo last commit (keep changes)
git reset --soft HEAD~1

# (human) Undo last commit (discard changes) — destructive
git reset --hard HEAD~1

# (human) Revert a pushed commit (creates new commit)
git revert <commit-hash>

# (human) Interactive rebase (clean up commits before PR)
git rebase -i HEAD~3
```

### Useful Aliases (add to ~/.gitconfig)
```ini
[alias]
    st = status -sb
    co = checkout
    br = branch
    lg = log --oneline --graph --decorate -20
    undo = reset --soft HEAD~1
    amend = commit --amend --no-edit
```

---

## ✅ Before Every PR

- [ ] Branch is up to date with main
- [ ] All commits are meaningful (squash if needed)
- [ ] CI passes, including the eval gate
- [ ] Self-review completed
- [ ] ADRs and `architecture.dsl` updated where the design changed
- [ ] PR description is complete

> The **per-commit** gate is in `AGENTS.md` — run it before staging, not at PR time.
