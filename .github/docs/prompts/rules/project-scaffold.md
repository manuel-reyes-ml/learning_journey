---
description: Project structure (incl. the dual agent-harness layer), uv environment management, ruff/mypy config, Makefile, Docker and CI
paths: ["pyproject.toml", "Dockerfile", ".dockerignore", "compose.yaml", "Makefile", ".pre-commit-config.yaml", ".github/**/*.yml", ".github/**/*.yaml", "*.toml", "uv.lock", "opencode.jsonc", ".claude/settings.json"]
---

# Project Scaffold — Structure, Tooling, Docker & CI

> Split from the former `python-production-standards.mdc` (v10.0 rules restructure).
> Corrected against **Correction 13** (uv + `uv sync --frozen`) and **Correction 14**
> (ADR / C4 / Structurizr artifacts in the tree).
> Synced to **Correction 28** (Python 3.14 floor, standard GIL build), **Correction 42**
> (dual harness: OpenCode writer + Claude Code read-only reviewer) and **Correction 67**
> (Claude Code plans, reviews and may read real data; OpenCode executes on code and
> synthetic data only).
> Lockfile flags corrected Oct 2026 (**CORRECTION 65**): `--locked` is the staleness check
> (CI, final Docker sync); `--frozen` skips it (Docker dependency layer only). See 📦 and 🐳.
> Reviewed Nov 2026: pinned uv image, non-root user, `persist-credentials: false`, a real
> DeepEval judge config (`DEEPEVAL_MODEL` does not exist), Structurizr vNext.

---

## 📁 Project Structure

```
project_name/
├── AGENTS.md                     # Portable agent contract — the single behaviour source
├── CLAUDE.md                     # 🆕 `@AGENTS.md` import + Claude-only addenda (see Harness Layer)
├── opencode.jsonc                # OpenCode config at the ROOT, not in .opencode/ (ADR-0001 §5a)
├── .opencode/                    # agents/ · commands/ · plugins/ ONLY — plural dir names
│   ├── agents/                   # docs-fix · docs-sync · eval-guardian
│   │   └── ...                   # learn · pattern-scout · security-auditor
│   └── commands/                 # thin wrappers → .github/docs/prompts/commands/
├── .claude/                      # 🆕 Claude Code — planner / reviewer harness (C42, C67)
│   ├── settings.json             # plan mode · deny/ask/allow · PreToolUse hook (committed)
│   ├── hooks/guard.py            # ENFORCEMENT — blocks commit/push, .env reads, data/* writes
│   ├── skills/<name>/SKILL.md    # thin stubs → .github/docs/prompts/commands/<name>.md
│   ├── agents/                   # GENERATED — scripts/build_claude_agents.py
│   ├── output-styles/learn.md    # GENERATED — Claude twin of learning-mode.md
│   └── rules/                    # LINKS → .github/docs/prompts/rules/ (ADR-0016)
├── .github/
│   ├── workflows/ci.yml
│   ├── docs/
│   │   ├── prompts/agents/       # 🆕 SHARED agent bodies (+ optional <n>.claude-delta.md)
│   │   ├── prompts/commands/     # 🆕 SHARED command bodies — edit here, never in wrappers
│   │   ├── prompts/rules/        # 🆕 Path-scoped rules — canonical SOURCE (ADR-0013)
│   │   │   ├── python-core.md    #   ← linked from .claude/rules/; OpenCode reads it
│   │   │   ├── observability.md  #     through `instructions` / agent bodies (generated)
│   │   │   ├── testing-and-eval.md
│   │   │   ├── project-scaffold.md
│   │   │   ├── architecture-docs.md
│   │   │   ├── ai-sdk-patterns.md
│   │   │   ├── streamlit-patterns.md
│   │   │   ├── git-workflow.md
│   │   │   └── learning-mode.md
│   │   └── templates/            # 🆕 README_template · MODEL_CARD · task_brief
│   ├── scripts/                  # 🆕 *_context.sh — context loaders for commands/skills
│   ├── plans/                    # 🆕 plan artifacts — the only planner write path (ADR-0004/0007)
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── .pre-commit-config.yaml       # 🆕 gitleaks · ruff · uv-lock · symlinks · hook-versions-check · claude-agents-check · opencode-agents-check
├── .python-version               # 🆕 3.14 — written by `uv python pin 3.14`
├── .env.example                  # committed, EMPTY values, APP_* keys only (see observability.md)
├── .gitignore                    # see git-workflow.md + the harness block below
├── docs/
│   ├── adr/                      # 🆕 Architecture Decision Records (MADR or Nygard)
│   │   ├── 0001-record-architecture-decisions.md
│   │   └── ...
│   └── diagrams/                 # GENERATED — `make diagrams` (Structurizr export), never hand-edited
├── architecture.dsl              # 🆕 Structurizr DSL — single C4 model source
├── src/
│   ├── __init__.py
│   ├── py.typed                  # PEP 561 — type hint support marker
│   ├── config/
│   │   ├── __init__.py
│   │   └── settings.py           # pydantic-settings — the ONLY place env is read
│   ├── cli.py                    # 🆕 the ONLY module that prints or exits — cli-patterns.md
│   ├── errors.py                 # 🆕 ExitCode (sysexits) + AppError family
│   ├── commands/                 # 🆕 one module per command, wired in [project.scripts]
│   ├── observability/
│   │   ├── __init__.py
│   │   ├── logging_setup.py      # configure_logging(): Rich console · --log-file JSONL · LOG_FORMAT=json
│   │   ├── redaction.py          # scrub() / redact_pii — every log sink AND every Rich print
│   │   └── provenance.py         # run manifests + sha256 helpers (provenance.md)
│   ├── core/
│   │   ├── __init__.py
│   │   └── processor.py
│   ├── ai/                       # LLM SDK integration (provider-agnostic)
│   │   ├── __init__.py
│   │   ├── provider.py
│   │   ├── schemas.py
│   │   ├── guardrails.py
│   │   └── observability.py
│   └── utils/
│       ├── __init__.py
│       └── validators.py
├── tests/
│   ├── conftest.py
│   ├── cassettes/                # recorded HTTP/LLM fixtures, replayed in CI (keys filtered)
│   ├── unit/
│   ├── integration/
│   ├── test_eval.py              # DeepEval evaluation tests
│   └── eval_dataset.json         # 30+ query-response pairs
├── app/                          # Streamlit — imports from src/ (see streamlit-patterns.md)
│   ├── main.py                   # entrypoint: st.navigation([...]) router
│   └── views/                    # page scripts — NOT `pages/` (st.navigation ignores it and warns)
├── scripts/                      # One-off scripts (synthetic data, migrations)
│   ├── build_claude_agents.py    # 🆕 generator — Claude subagents have no import mechanism
│   ├── build_opencode_agents.py  # 🆕 generator — OpenCode 2.x does not expand {file:...} (ADR-0001 §14)
│   ├── check_hook_versions.py    # 🆕 read-only check — hook pins match uv.lock (C21 item 6)
│   └── format_on_edit.py         # 🆕 OpenCode format-on-edit — runs the commit's ruff-format hook (ADR-0013)
├── data/
│   ├── synthetic/                # ✅ In Git — demo data
│   └── .gitkeep
├── logs/                         # gitignored, disposable: --log-file JSONL, scratch eval output
├── runs/                         # 🆕 durable provenance: <run_id>/manifest.json (published runs committed)
├── Dockerfile
├── .dockerignore
├── Makefile
├── pyproject.toml                # PEP 621 — project config (preferred over setup.py)
├── uv.lock                       # 🆕 committed — exact pins + hashes
└── README.md
```

### `py.typed` Marker (PEP 561)
Every `src/` package includes an empty `py.typed` file. This tells tools like
`mypy` that the package ships inline type hints. Create it:
```bash
touch src/py.typed
```

---

## 🤖 Agent Harness Layer (dual harness — CORRECTION 42)

> Kept deliberately short. The reasoning lives in the ADRs, not here.

- **One contract.** `AGENTS.md` is the behaviour source. `CLAUDE.md` = `@AGENTS.md` +
  Claude-only addenda. Keep Claude Code's `/config` → *Project instructions* on the
  default (`claude-md-or-agents-md`): the load-both mode is expected to double-load
  `AGENTS.md` alongside the import — confirm with `/memory` before ever changing it.
- **Generated ≠ edited.** `.claude/agents/` and `.claude/output-styles/` are build outputs —
  edit the source (`.github/docs/prompts/agents/`), then `make claude-gen`. Drift is blocked by
  pre-commit and re-checked in CI. `.claude/rules/*.md` are links to
  `.github/docs/prompts/rules/`: edit the source, nothing to rebuild. A new rule needs a link
  (`ln -s ../../.github/docs/prompts/rules/<name>.md .claude/rules/`).
  In `.opencode/agents/` only the body is generated (same prompts + `.github/docs/prompts/rules/`);
  the frontmatter stays hand-edited. `make opencode-agents`; `make harness-gen` does both.
- **Enforcement lives in config.** `.claude/settings.json` permissions + `hooks/guard.py`.
  Prose in `CLAUDE.md` or a rule is guidance, not a boundary (CORRECTION 39 §11).
  Allowlists follow CORRECTION 65 too: allow `uv lock --check` / `uv sync --locked`, never
  `uv sync --frozen`. Attribution is `"attribution": {"commit": "", "pr": ""}` —
  `includeCoAuthoredBy` is deprecated (Claude Code ≥ 2.0.62); never set both.
- **Let Claude Code check its own files.** An agent or skill with an invalid header is
  skipped without an error; `make claude-validate` (also in CI) is what catches it (ADR-0015).
- **Hard stops go in `policies`** (`opencode.jsonc`), not only in an agent's `permissions`: a
  subagent runs on its own rules, the built-in `general` and `explore` included (ADR-0014).
- **Verify path-scoped rules load.** A `.claude/rules/*.md` with a `paths:` list
  loads only when Claude *reads* a matching file. Parser bugs on `paths:` formats have been
  reported (anthropics/claude-code #13905, #17204) — after a change, have Claude read a
  matching file and look for `Loaded .github/docs/prompts/rules/<rule>.md` under the read.
  `/memory` doesn't list path-scoped rules.
- **Commit:** `settings.json`, `hooks/`, `skills/`, `agents/`, `rules/`, `output-styles/`.
  **Never commit:** `**/.claude/settings.local.json`, `**/CLAUDE.local.md`,
  `**/.claude/agent-memory-local/` (see the `.gitignore` block below).
- **Privacy boundary (C67 · ADR-0010).** Claude models may read real data, read-only, in
  the proprietary 1099 / DataVault repo — with Daybright's approval, model training off
  and the transcript-sharing `env` flags set. OpenCode Go models get code and synthetic
  data only: `read`, `edit` and shell denies on `data/raw|processed|outputs` in
  `opencode.jsonc` and every agent. The C42 §7 deny-all *tripwire* is retired. Public
  repos stay synthetic-only.
- **Size.** `CLAUDE.md` + `AGENTS.md` ≤ ~200 lines combined; push depth into skills and ADRs.

---

## 📦 Environment & Dependencies (uv)

`uv` (Astral, Rust) is the environment + dependency manager — it replaces pip, venv, pyenv,
and pip-tools with one fast binary, and is the 2026 default. `pyproject.toml` is the single
source of truth; **no `requirements.txt` anywhere**.

```bash
uv init                     # scaffold pyproject.toml
uv python pin 3.14          # writes .python-version — standard GIL build, never 3.14t
uv add polars pydantic pydantic-settings structlog stamina rich   # runtime deps
uv add pandas openpyxl                    # retained boundaries only (templates, plotting)
uv add --optional excel fastexcel         # Polars' calamine reader for .xlsx ingestion
uv add --dev pytest pytest-cov pytest-asyncio pytest-recording ruff mypy pre-commit deepeval
                                          # dev-only → [dependency-groups]. pytest-cov: CI passes --cov;
                                          # pytest-recording: cassettes; pre-commit: CI runs the locked copy
uv sync                     # reproduce the exact locked env on any machine
uv sync --locked            # CI: fail if uv.lock is stale instead of rewriting it
uv sync --frozen            # Docker dependency layer only: install uv.lock as-is, no check
uv run pytest               # run inside the env (no manual activate)
```

- **Commit `uv.lock`** — it pins exact versions/hashes for reproducible installs.
- **`--locked` vs `--frozen` — they are not interchangeable.** Both refuse to rewrite
  `uv.lock`. Only `--locked` *checks* it against `pyproject.toml` and fails when it is
  stale; `--frozen` installs whatever the lock says without looking, so a stale lock passes
  silently. Use `--locked` wherever the check can run; `--frozen` only where it cannot
  (a Docker layer built before every `pyproject.toml` is in the image).
- **`requires-python = ">=3.14"` in `pyproject.toml` is THE single declaration** of the
  Python floor; ruff, mypy, the Docker base image and the CI interpreter are its consumers.
- Dev tools go in `[dependency-groups]`, keeping runtime deps lean.
- `uv run <cmd>` auto-activates the env; no `source .venv/bin/activate` needed.
- **Pin uv itself and bound every add** (CORRECTION 65 — mirrors `learning_journey`):
  ```toml
  [tool.uv]
  required-version = ">=0.13"   # an older uv fails fast instead of writing a different lock
  add-bounds = "major"          # `uv add polars` writes polars>=2.1,<3 — majors are deliberate
  ```
  Keep `required-version`, the `uv-pre-commit` rev and the Docker `uv` image tag in step.

> ⏸️ **Conda exception — one project only.** Conda earns a place in **Crucible only**, and
> only if it grows heavy numerical / CUDA / C++ (BLAS/compiled) backends where its binary
> channels resolve compiled scientific stacks more cleanly than wheels. Every other project
> stays uv-only.

---

## 🔧 Tooling Configuration

> **2026 stack:** `uv` (env + deps) · `ruff` (lint + format + import sort) · `mypy` (types).
> This collapses pip/venv, Black, isort, and flake8 into two Rust binaries — one config file.
>
> **Python version is `3.14` everywhere** (CORRECTION 28) — `requires-python`, ruff target,
> mypy target, the Docker base image and CI must agree. A mismatch means CI checks syntax
> the runtime will never see. **Standard GIL build only — never `python3.14t`.**

### Ruff (Linting + Formatting — replaces Black, isort, flake8)
```toml
# pyproject.toml
[tool.ruff]
target-version = "py314"
line-length = 88

[tool.ruff.lint]
select = [
    "E",    # pycodestyle errors
    "F",    # pyflakes
    "I",    # isort (import sorting)
    "W",    # pycodestyle warnings
    "UP",   # pyupgrade (modern Python syntax)
    "B",    # flake8-bugbear
    "SIM",  # flake8-simplify
    "RUF",  # ruff-specific (already on in learning_journey)
    "DTZ",  # naive datetimes — knowledge-time / point-in-time data (AFC, Crucible) depends on tz
    "S",    # flake8-bandit — hardcoded secrets (S105/S106), subprocess, unsafe yaml/pickle
]
ignore = ["E501"]  # line length handled by formatter

[tool.ruff.lint.per-file-ignores]
"tests/**" = ["S101"]           # pytest asserts
"scripts/**" = ["S311"]         # random for synthetic data generators is fine

[tool.ruff.lint.isort]
known-first-party = ["src"]

[tool.ruff.format]
quote-style = "double"
```

### Formatting (`ruff format` — Black is retired)
`ruff format` is a drop-in Black replacement (~99.9% identical output, far faster) and
ships the "2026 style" in Ruff ≥ 0.15. **Do not run Black separately** — one tool, one config.
Import sorting is Ruff's `I` lint rule; no standalone `isort`.

### mypy (Type Checking)
```toml
[tool.mypy]
python_version = "3.14"
strict = false          # tighten to true as a project matures
warn_return_any = true
warn_unused_configs = true
plugins = ["pydantic.mypy"]   # types Settings / Field() / model_validate correctly
```
> `ty` is still **beta, 0.0.x** (0.0.96, Nov 2026; breaking changes between any two
> versions) — stay on mypy. **Falsifier:** a stable ty release; then run it beside mypy first.

### pytest

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = ["--strict-markers", "--strict-config", "--record-mode=none"]  # CI never calls a live API
asyncio_mode = "auto"                            # async def tests run without a decorator
asyncio_default_fixture_loop_scope = "function"
filterwarnings = ["error::DeprecationWarning:src.*"]  # our own deprecations fail the suite
```

`--record-mode=none` makes any request without a cassette fail; `make record` re-records
locally with `--record-mode=once` (a later flag wins). Details in `testing-and-eval.md`.

### Pre-commit — CORRECTION 21 tiers

```yaml
# .pre-commit-config.yaml — every hook is also run by CI (hooks ⊂ CI). Pins via
# `make hooks-update` (`autoupdate --freeze` → SHAs, C21); uv-pre-commit stays in step with uv (C65).
default_install_hook_types: [pre-commit, commit-msg]   # `make hooks` installs both
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks    # Tier A
    rev: v6.0.0
    hooks:
      - {id: trailing-whitespace}
      - {id: end-of-file-fixer}
      - {id: check-yaml}
      - {id: check-toml}
      - {id: check-added-large-files}
      - {id: check-merge-conflict}
      - {id: detect-private-key}
  - repo: https://github.com/astral-sh/ruff-pre-commit      # Tier A — check BEFORE format
    rev: v0.17.6
    hooks:
      - {id: ruff-check, args: [--fix]}
      - {id: ruff-format}
  - repo: https://github.com/astral-sh/uv-pre-commit        # Tier A
    rev: 0.13.9
    hooks:
      - {id: uv-lock}
  - repo: https://github.com/gitleaks/gitleaks              # Tier A
    rev: v8.30.0
    hooks:
      - {id: gitleaks}
  - repo: https://github.com/kynan/nbstripout               # Tier B — repos with notebooks
    rev: 0.9.2
    hooks:
      - {id: nbstripout}
  - repo: https://github.com/compilerla/conventional-pre-commit   # Tier C — commit-msg
    rev: v4.5.0
    hooks:
      - {id: conventional-pre-commit, stages: [commit-msg]}
  # + check-symlinks and destroyed-symlinks (the .claude/rules/ links)
  # + the local hooks: hook-versions-check · claude-agents-check · opencode-agents-check
```

- **`default_install_hook_types` is what installs the commit-msg hook.** A plain
  `pre-commit install` installs only `pre-commit`, so Conventional Commits would be
  declared but never enforced (verified: with the key, both hooks are installed).
- **`nbstripout` is the git-boundary PII layer** (PostCheck's three layers: source
  boundary → `redact_pii` → `nbstripout`). Verified: a notebook output containing an SSN
  was stripped before commit. Notebooks are how this roadmap works in VS Code — every
  repo with an `.ipynb` gets Tier B.
- mypy stays out of the hooks (CI only): the `mirrors-mypy` hook runs in an isolated env
  where third-party types degrade to `Any` (recorded as an ADR in the scopes).
- **Local hook scripts are stdlib-only.** A `repo: local` hook with `language: system`
  runs the `python3` on PATH — outside the project's packages — so a script that imports
  one (e.g. `learning_journey.paths`) crashes in the hook while passing every test, since
  pytest runs inside the venv. Derive the repo root from `__file__`, and keep a test that
  parses each hook script's imports against `sys.stdlib_module_names`.
- Revs current on 30 Nov 2026 (`pre-commit autoupdate`); uv-pre-commit has 0.13.10 —
  move it together with `required-version` and the Docker `uv` tag.

---

## 🔨 Makefile Standard Targets

```makefile
.PHONY: help sync hooks test lint format eval diagrams docker-build docker-run clean \
        claude-agents claude-gen claude-check claude-validate \
        opencode-agents opencode-agents-check harness-gen harness-check

# Generators are stdlib-only; same interpreter as the pre-commit hooks.
PYTHON ?= python3
# Comments on their own lines: in Make, text before a trailing `#` becomes part of the value.
# PROJECT_NAME had no default, so `docker build -t $(PROJECT_NAME) .` ran with an empty tag.
PROJECT_NAME ?= $(notdir $(CURDIR))
# Pin the Structurizr image like every other tool (replace with a real release tag).
STRUCTURIZR_IMAGE ?= structurizr/structurizr:<pinned-tag>
# The Claude Code release claude-validate downloads; raise it with your own `claude --version`.
CLAUDE_VALIDATOR_VERSION ?= 2.1.358

help:                ## List targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-22s %s\n", $$1, $$2}'

sync:                ## Install the locked env (fails if uv.lock is stale)
	uv sync --locked

hooks:               ## Install pre-commit + commit-msg hooks
	uv run pre-commit install --install-hooks

test:                ## Run all tests
	uv run pytest tests/ -v

lint:                ## Run linting (ruff + mypy)
	uv run ruff check src/ tests/
	uv run mypy src/

format:              ## Auto-format code (ruff format + lint autofix)
	uv run ruff format src/ tests/
	uv run ruff check --fix src/ tests/

eval:                ## Run AI evaluation tests
	uv run deepeval test run tests/test_eval.py

record:              ## Re-record HTTP/LLM cassettes (local only — needs keys; synthetic inputs)
	uv run pytest --record-mode=once

diagrams:            ## Export C4 views from architecture.dsl to Mermaid for the README
	# structurizr-cli is end-of-life; the consolidated `structurizr` tool has the same export
	docker run --rm -v "$(CURDIR):/usr/local/structurizr" $(STRUCTURIZR_IMAGE) \
		export -workspace /usr/local/structurizr/architecture.dsl -format mermaid \
		-output /usr/local/structurizr/docs/diagrams

docker-build:        ## Build Docker image
	docker build -t $(PROJECT_NAME) .

docker-run:          ## Run Docker container
	docker run -p 8501:8501 --env-file .env $(PROJECT_NAME)

claude-agents:       ## Regenerate .claude/agents/ + output-styles/ from shared prompts
	$(PYTHON) scripts/build_claude_agents.py

claude-gen: claude-agents  ## Regenerate every Claude Code artifact (rules are links)

claude-check:        ## Fail if any generated Claude file is stale (CI / pre-commit)
	$(PYTHON) scripts/build_claude_agents.py --check

claude-validate:     ## Let Claude Code check every agent and skill header (CI; no login)
	npx --yes @anthropic-ai/claude-code@$(CLAUDE_VALIDATOR_VERSION) plugin validate .

opencode-agents:     ## Regenerate the BODY of .opencode/agents/*.md (frontmatter hand-edited)
	$(PYTHON) scripts/build_opencode_agents.py

opencode-agents-check: ## Fail if an OpenCode agent body is stale or orphaned
	$(PYTHON) scripts/build_opencode_agents.py --check

harness-gen: claude-gen opencode-agents        ## Regenerate every harness artifact
harness-check: claude-check opencode-agents-check  ## Drift check for both harnesses

clean:               ## Remove build artifacts
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	rm -rf .pytest_cache .ruff_cache htmlcov dist build
```

---

## 🐳 Docker Patterns

### Dockerfile Template — `--frozen` dependency layer, `--locked` final sync
```dockerfile
# syntax=docker/dockerfile:1
# C28 standard GIL build. Comments go on their own line: a trailing "# ..." after an
# instruction is parsed as arguments and breaks the build. Digest-pin for byte-reproducibility.
FROM python:3.14-slim

# Pinned, never :latest — in step with [tool.uv] required-version and uv-pre-commit (C65).
COPY --from=ghcr.io/astral-sh/uv:0.13.9 /uv /usr/local/bin/uv

# LOG_FORMAT=json: in a container stderr IS the record — JSON lines, Rich silent.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PYTHONUNBUFFERED=1 \
    LOG_FORMAT=json

WORKDIR /app

# Layer-cache dependencies separately from source.
# --frozen here: uv cannot check the lock until every pyproject.toml is in the image.
# (Workspace repos: use --no-install-workspace instead of --no-install-project.)
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-install-project --no-dev

# --locked here: everything is present now, so assert uv.lock matches pyproject.toml.
COPY . .
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev

# Non-root. No `chown -R /app`: the app only reads /app, and a recursive chown would
# duplicate the whole venv into another layer.
RUN useradd --create-home --uid 10001 app
USER app

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8501
# slim has no curl; probe Streamlit's health endpoint with the stdlib.
HEALTHCHECK --interval=30s --timeout=5s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8501/_stcore/health', timeout=4)"
CMD ["streamlit", "run", "app/main.py", "--server.port=8501", "--server.address=0.0.0.0"]
```

The final `--locked` is the point: it **fails the build if `uv.lock` is out of sync with
`pyproject.toml`** rather than silently re-resolving. The first layer uses `--frozen`
because the lock can't be checked yet; it still installs exactly the locked versions, and
the `--locked` sync after `COPY . .` validates them. That split is the pattern in uv's own
Docker guide (*Intermediate layers*). It makes the **dependency set** reproducible; a
**byte-reproducible image** also needs the base image pinned by digest. Claim only the one
you have. `dbt` v2 downloads a binary at build time, so both syncs need HTTPS to its CDN
(C66 §6). **Never `pip install` in a Dockerfile on this roadmap.**

### Docker Compose — multi-service flagships (PostCheck, Crucible)

```yaml
# compose.yaml — PostCheck's exit criterion: `docker compose up` works from a clean clone.
services:
  worker:
    build: .
    command: ["postcheck-worker"]       # [project.scripts] entry point
    env_file: [{path: .env, required: false}]
    environment:
      LOG_FORMAT: json                  # stderr is a JSON stream; Rich stays silent
    volumes:
      - ./data:/app/data:ro             # synthetic inputs, read-only
      - ./runs:/app/runs                # provenance survives the container
    healthcheck:
      test: ["CMD", "python", "-c", "import pathlib, sys; sys.exit(not pathlib.Path('/tmp/worker.ready').exists())"]
      interval: 10s
      retries: 5
  app:
    build: .
    env_file: [{path: .env, required: false}]
    environment:
      LOG_FORMAT: json
    ports: ["8501:8501"]
    depends_on:
      worker:
        condition: service_healthy      # wait until ready, not merely started
    restart: unless-stopped
```

- `depends_on: condition: service_healthy` waits for the healthcheck; a bare `depends_on`
  only waits for the container to *start*. Validate with `docker compose config --quiet`
  (verified on Compose v5.7).
- `env_file` with `required: false` lets a clean clone start on synthetic defaults.
- `runs/` is a bind mount so manifests outlive the container; `logs/` is not mounted —
  container logs are `docker compose logs`, already JSON.

### .dockerignore Template
```
.git
.github/
.cursor/
.opencode/
.claude/
AGENTS.md
CLAUDE.md
CLAUDE.local.md
opencode.jsonc
.cursorignore
.pre-commit-config.yaml
.mcp.json
.env
.env.*
*.md
# The final `uv sync` builds the project itself: a pyproject `readme =` / `license-files =`
# that points at an excluded file fails the build. Keep them in the context.
!README.md
Makefile
tests/
notebooks/
docs/
architecture.dsl
logs/
data/raw/
data/processed/
data/outputs/
__pycache__/
*.pyc
.pytest_cache/
.ruff_cache/
.mypy_cache/
.deepeval/
.coverage
htmlcov/
dist/
build/
.venv/
```

### Rules
- Dockerfile lives in project root
- `.dockerignore` keeps image small and secure (no tests, no real data, no secrets)
- Multi-stage builds for production (Stage 2+ optimization)
- `--env-file .env` for API keys at runtime — never bake secrets into images. Note that
  `--env-file` injects real environment variables, where pydantic-settings' `extra="forbid"`
  does **not** catch typos (it only checks `.env` *file* keys) — see `observability.md`
- Docker also hosts **Structurizr local** (the vNext replacement for Structurizr Lite) for
  local C4 rendering (see `architecture-docs.md`)
- The image carries **none** of the agent harness — it is development tooling, not runtime

### .gitignore — agent-harness entries
```
# Claude Code — personal, never committed. `**/` covers nested .claude/ dirs;
# a bare `.claude/...` pattern is anchored to the root and misses subdirectories.
**/.claude/settings.local.json
**/CLAUDE.local.md
**/.claude/agent-memory-local/

# Cursor — retired editor (ADR-0013). Rule sources live in .github/docs/prompts/rules/;
# ignore any .cursor/ that an editor or an old checkout recreates.
.cursor/
```

---

## 🚀 CI Pipeline (GitHub Actions)

Every project ships CI. The lint / type / test / eval sequence is **merge-blocking** via
a repository ruleset (or classic branch protection) on `main` — see `git-workflow.md`.

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

permissions:
  contents: read                     # least privilege — CI only reads the repo

env:
  TTY_COMPATIBLE: "1"                # Rich: colour in the Actions log viewer…
  TTY_INTERACTIVE: "0"               # …but no animation frames (Rich's documented CI setting)

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true           # a new push cancels the superseded run

# Every action is pinned to a full commit SHA, release in the trailing comment.
jobs:
  quality:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    steps:
      - name: Check out code
        uses: actions/checkout@d23441a48e516b6c34aea4fa41551a30e30af803  # v6.1.0
        with:
          persist-credentials: false   # CI never pushes; don't leave the token in .git/config

      - name: Install uv and Python
        uses: astral-sh/setup-uv@bec219d24cd3e171d82865faccec33120bb574f4  # v10.1.0
        with:
          python-version: "3.14"       # CORRECTION 28 — matches requires-python
          enable-cache: true           # caches uv's package cache, keyed on uv.lock

      - name: Install locked dependencies
        run: uv sync --locked          # fails if uv.lock is stale instead of rewriting it

      - name: Cache pre-commit environments
        # A Node 24 release: GitHub removed Node 20 from runners on 23 Sep 2026.
        uses: actions/cache@55cc8345863c7cc4c66a329aec7e433d2d1c52a9  # v6.1.0
        with:
          path: ~/.cache/pre-commit
          key: pre-commit-${{ runner.os }}-${{ hashFiles('.pre-commit-config.yaml') }}

      - name: Pre-commit hooks (gitleaks · ruff · lock + hook drift · harness drift)
        # `uv run`, not `uvx`: uvx fetches whatever pre-commit is newest at run time;
        # uv run uses the version pinned in uv.lock (dev group).
        run: uv run pre-commit run --all-files --show-diff-on-failure
        # Superset of the local gate: anything a --no-verify commit slipped past lands
        # here — including hook-versions-check and claude-agents / opencode-agents drift.

      - name: Claude Code — validate agents and skills
        run: make claude-validate

      - name: Lint
        run: uv run ruff check src/ tests/

      - name: Format check
        run: uv run ruff format --check src/ tests/

      - name: Type check
        run: uv run mypy src/

      - name: Test (cassettes only — addopts has --record-mode=none)
        run: uv run pytest tests/ -v --cov=src --cov-report=term-missing --cov-fail-under=80

      - name: AI evaluation (blocking gate)
        run: uv run deepeval test run tests/test_eval.py
        env:
          # There is NO `DEEPEVAL_MODEL` variable — DeepEval ignores it and falls back to its
          # default judge. The judge is built explicitly in conftest.py from `settings`
          # (testing-and-eval.md), so CI sets the two APP_ fields that settings reads.
          APP_EVAL_JUDGE_PROVIDER: ${{ vars.EVAL_JUDGE_PROVIDER }}   # e.g. anthropic
          APP_EVAL_JUDGE_MODEL: ${{ vars.EVAL_JUDGE_MODEL }}         # e.g. claude-sonnet-5-5
          APP_ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          DEEPEVAL_TELEMETRY_OPT_OUT: "1"
          CONFIDENT_OPEN_BROWSER: "0"
          DEEPEVAL_NO_INSPECT_PROMPT: "1"
```

- **No `pip install ".[dev]"`** — that path predates the uv standard and bypasses the lock.
- **`--locked`, never `--frozen`, in CI.** `--frozen` would install a stale lock without
  complaint; `--locked` is what makes CI the staleness gate (the `uv-lock` hook is the
  local one). Workspaces: `uv sync --all-packages --all-groups --locked`.
- **Pin every action to a full commit SHA** with its release in a comment
  (`@d23441a…  # v6.1.0`). Tags are movable pointers; SHAs are not. `astral-sh/setup-uv`
  publishes **no floating major tag** — `@v10` fails with *Unable to resolve action* — so
  it can only be pinned by release or SHA. Resolve a release's commit SHA with
  `git ls-remote https://github.com/<owner>/<repo> 'refs/tags/<tag>*'` — when a `^{}`
  line appears (annotated tag), that line's SHA is the commit. Move pins on the
  dependency-update cadence, never by drift.
- **Python comes from `setup-uv`'s `python-version` input** — no `actions/setup-python`,
  no separate `uv python install` step.
- Cache uv, not pip.
- Harness drift (`make harness-check`) runs through the pre-commit step — no separate job.
  `make claude-validate` is its own step: it needs Node, which the runner image has.
- The eval job is a gate, not a report. See `testing-and-eval.md`.
- **The LLM-judged gate runs in CI on synthetic data only**, the judge key a repository
  secret; real-data evals never run in CI. Without the key in CI, the gate runs via
  `make eval` and the README says so. See `testing-and-eval.md`.
- **Proposed:** `zizmor` (workflow security audit) as a Tier A pre-commit hook, so CI
  inherits it (CORRECTION 21's hooks-⊂-CI rule).
- **Python 3.15** shipped 9 Oct 2026. The floor stays 3.14 (C28). Add a non-blocking 3.15
  canary only once every runtime dependency ships 3.15 wheels.
