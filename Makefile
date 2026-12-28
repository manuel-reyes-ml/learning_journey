# learning_journey — task entry points.
#
# Every task has exactly one spelling here. Hooks, CI and I all call the same
# target, so "works on my machine" and "passes in CI" cannot drift apart.
#
# `make claude-agents` is named in the banner of every generated agent file and
# in the failure message of the claude-agents-check hook — this file is what
# makes that instruction real.

# Not named UV: uv sets UV (the path to its own binary) for every process it starts.
# Under `uv run pre-commit` (make hooks-run) that value would win over `?=` here, and
# hooks would run `/path/to/uv dbt ...` ("unrecognized subcommand"). Also not UV_*:
# that prefix belongs to uv's own settings (UV_LOCKED, UV_NO_SYNC, ...).
UVRUN ?= uv run
PYTHON ?= $(UVRUN) python
PRE_COMMIT ?= $(UVRUN) pre-commit

# := works out the value once, when Make reads the line. Use it for fixed values
# and $(shell ...) results.
RECON_OUT := $(CURDIR)/data_test_recontoy

# ?= assigns only if nothing has set the variable yet: not the command line, not an
# environment variable, not an earlier line. Use it for defaults that people can override.
PARTICIPANTS ?= 50  # lets you run make docker-run PARTICIPANTS=200 without editing the file.

MARKET_DBT := foundations/dbt/market_rehearsal

# Where market-load writes the DuckDB (learning_journey.paths.MARKET_DB, resolved from
# the repo root). Set LJ_MARKET_DB to an absolute path to move it, as Docker does.
MARKET_DB  := $(or $(LJ_MARKET_DB),$(MARKET_DBT)/market.duckdb)

# How dbt-check runs `dbt fmt`. Empty (default): rewrite files in place, for the
# pre-commit hook and for you. CI passes DBT_FMT_FLAGS=--check: list unformatted
# files and exit 1, never rewrite. A mode, not style config: style stays in .sqlfluff.
DBT_FMT_FLAGS ?=

# Published dbt docs site (GitHub Pages serves main:/docs). Absolute, because the
# dbt commands run from inside MARKET_DBT.
DOCS_SITE := $(CURDIR)/docs/dbt-docs

# Which security-master delivery market-gen writes: 1 (default) or 2 (with changes).
# `make market VENDOR_DAY=2` loads day 2 into your DEV database. Snapshot history
# can't be undone there (not even by --full-refresh): to start over, delete market.duckdb.
VENDOR_DAY ?= 1

# The Claude Code release that claude-validate downloads, here and in CI. Raise it when you
# update your own Claude Code (`claude --version`); Dependabot doesn't track it.
# Not named CLAUDE_CODE_VERSION: some shells already export that, and it would win over ?=.
CLAUDE_VALIDATOR_VERSION ?= 2.1.358

SPELLER := courses/cs50_harvard/code/05_data_structures/speller/py_src
CODE_PATHS := foundations scripts llm-api-smoke-test $(SPELLER)

.DEFAULT_GOAL := help

# A good habit is ?= for settings you can change and := for everything else.
# Save plain = for when you really want late (lazy) evaluation.

.PHONY: help sync hooks hooks-run hooks-update claude-agents claude-agents-check \
		claude-validate lint format test claude-gen opencode-agents \
		opencode-agents-check opencode-agents-list harness-gen harness-check docker-build docker-run \
		docker-stop docker-remove market-gen market-load market-build market-bootstrap market \
		dbt-check market-unit market-docs market-snapshot-scenario

help:  					## Show the available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

# --- environment -------------------------------------------------------------

sync:  					## Install every workspace member and every dependency group
	uv sync --all-packages --all-groups

# --- git hooks ---------------------------------------------------------------

hooks:  				## Install pre-commit into .git/hooks (pre-commit + commit-msg + pre-push stages)
	$(PRE_COMMIT) install --install-hooks

hooks-run:  			## Run every hook against every file
	$(PRE_COMMIT) run --all-files

hooks-update:  			## Refresh hook pins and freeze them to SHAs
	$(PRE_COMMIT) autoupdate --freeze

# --- Claude Code harness -----------------------------------------------------

claude-agents:			## Regenerate .claude/agents/ and .claude/output-styles/ from shared prompts
	$(PYTHON) scripts/build_claude_agents.py

claude-agents-check:	## Fail if any generated agent file is stale
	$(PYTHON) scripts/build_claude_agents.py --check

# Claude Code skips an agent or skill whose header is not valid YAML, and the session shows
# no error. The checks above can't see that: they compare a file with its own source.
# This asks Claude Code itself (no login needed) confirms that it can read the header (the lines
# between the --- marks) of each agent and skill. CI runs the same target.
claude-validate:		## Let Claude Code check every agent and skill header (CI runs it too)
	@if command -v claude >/dev/null; then claude plugin validate .; \
	else npx --yes @anthropic-ai/claude-code@$(CLAUDE_VALIDATOR_VERSION) plugin validate .; fi

# Rules need no target: .claude/rules/*.md are links to .github/docs/prompts/rules/ (ADR-0016).
claude-gen: claude-agents	## Regenerate every Claude Code artifact

# --- OpenCode harness ----------------------------------------------------------
# OpenCode 2.x does not expand {file:...} in agent files (ADR-0001 §14), so the
# agents are generated from templates the same way the Claude agents are.

opencode-agents:		## Regenerate the BODY of .opencode/agents/*.md (frontmatter is hand-edited)
	$(PYTHON) scripts/build_opencode_agents.py

opencode-agents-check:	## Fail if any generated OpenCode agent is stale or orphaned
	$(PYTHON) scripts/build_opencode_agents.py --check

opencode-agents-list:	## Show each OpenCode agent and the files its body is built from
	$(PYTHON) scripts/build_opencode_agents.py --list

harness-gen: claude-gen opencode-agents	 ## Regenerate every harness artifact (Claude + OpenCode)

harness-check: claude-agents-check opencode-agents-check  ## Drift check for both harnesses (the same two checks pre-commit runs)

# --- quality -----------------------------------------------------------------
# Paths match the `files:` scope of the ruff hooks in .pre-commit-config.yaml.
# If one changes, change the other.

lint:					## Lint the real code paths
	$(UVRUN) ruff check $(CODE_PATHS)

format:					## Format the real code paths
	$(UVRUN) ruff format $(CODE_PATHS)

# --- tests -------------------------------------------------------------------
# One invocation per workspace member, on purpose. pytest reads exactly ONE
# config file per run, so a single root-level run would discard each member's
# [tool.pytest.ini_options] and collide their identically-named `tests` packages.

test:					## Run every workspace member's test suite
	$(UVRUN) pytest llm-api-smoke-test/tests
	$(UVRUN) pytest $(SPELLER)/tests
	$(UVRUN) pytest foundations/tests
	$(UVRUN) pytest scripts/tests

# --- Docker image -------------------------------------------------------------

# Your Macs build arm64 images, but most cloud servers and CI run amd64.
# docker buildx build --platform linux/amd64

docker-build:			## Build the Docker image
	docker build -f foundations/Dockerfile -t recon-toy .

docker-run:				## Run recon-toy in Docker; results land in ./data_test_recontoy
	mkdir -p "$(RECON_OUT)"
	docker run --rm \
	--mount type=bind,src="$(RECON_OUT)",dst=/data \
	recon-toy --participants $(PARTICIPANTS)

docker-stop:			## Stop the Docker container
	docker stop recon-toy

docker-remove:  		## Remove the Docker image
	docker rmi recon-toy

# --- market rehearsal (dbt) ---------------------------------------------------

market-gen:				## Generate bars, events, security master (VENDOR_DAY) + the gen_manifest seed
	$(PYTHON) foundations/src/learning_journey/scripts/gen_market_seed.py --vendor-day $(VENDOR_DAY)

market-load:			## Load bars, events + security master into market.duckdb (raw_market schema)
	$(UVRUN) load-market-seed

market-build:			## dbt build from the project folder (the same folder the extension uses)
	cd $(MARKET_DBT) && $(UVRUN) dbt build --profiles-dir .

# dbt runs an incremental model's unit tests BEFORE it builds the model, and those
# tests read the model's own table (`this`). In a NEW DuckDB (a fresh clone, every CI
# run) that table doesn't exist yet and the unit test errors. So `make market` checks
# for the DB file before loading: only when it's new does it first create every model
# with zero rows (market-bootstrap); fct_market__rvol's empty-table guard then turns
# the real build into a full load. An existing dev DB skips that pass, so your dev
# build never goes through an empty state.
# Added an incremental model with unit tests to an existing DB? Run
# `make market-bootstrap` once, then `make market-build`.
#
# `dbt run` builds models only, never snapshots or seeds. A model that reads a snapshot fails
# on a new DB ("table does not exist"), so the empty snapshot table is created first.
# dbt build does seeds, models, snapshots and tests in dependency order (DAG).
market-bootstrap:		## Create every snapshot and model with zero rows (dbt snapshot/run --empty)
	cd $(MARKET_DBT) && $(UVRUN) dbt seed --empty --profiles-dir .
	cd $(MARKET_DBT) && $(UVRUN) dbt snapshot --empty --profiles-dir .
	cd $(MARKET_DBT) && $(UVRUN) dbt run --empty --profiles-dir .

market: 				## Full pipeline: generate -> load -> [empty pass, new DB only] -> build
	@new_db=0; [ -f "$(MARKET_DB)" ] || new_db=1; \
	$(MAKE) market-gen && $(MAKE) market-load && \
	if [ $$new_db = 1 ]; then \
		echo "market: new DuckDB ($(MARKET_DB)), creating every model empty first"; \
		$(MAKE) market-bootstrap; \
	fi && \
	$(MAKE) market-build

# A snapshot shows history only after 2+ runs over a CHANGING source. CI starts from an
# empty DuckDB, so `make market` there only ever sees one version. This target replays
# the vendor's deliveries on a THROWAWAY database, never your dev market.duckdb:
#   day 1 -> build · day 2 -> build · day 2 again -> build + the scenario test.
# `target: export VAR := value` sets VAR for every command of this target, sub-makes
# included, so the generator, the loader and dbt all use the same throwaway files.
SNAPSHOT_SCENARIO_DIR := $(CURDIR)/$(MARKET_DBT)/target/snapshot_scenario
market-snapshot-scenario: export LJ_MARKET_DB := $(SNAPSHOT_SCENARIO_DIR)/scenario.duckdb
market-snapshot-scenario: export LJ_DATA_MARKET_DIR := $(SNAPSHOT_SCENARIO_DIR)/data
market-snapshot-scenario:
	rm -rf $(SNAPSHOT_SCENARIO_DIR)
	$(MAKE) market-gen VENDOR_DAY=1 && $(MAKE) market-load && $(MAKE) market-bootstrap \
		&& $(MAKE) market-build
	$(MAKE) market-gen VENDOR_DAY=2 && $(MAKE) market-load && $(MAKE) market-build
	$(MAKE) market-gen VENDOR_DAY=2 && $(MAKE) market-load
	cd $(MARKET_DBT) && $(UVRUN) dbt build --profiles-dir . --vars '{snapshot_scenario: true}'


dbt-check:				## dbt parse + check + fmt + lint for market_rehearsal (CI: DBT_FMT_FLAGS=--check)
	cd $(MARKET_DBT) && $(UVRUN) dbt parse && $(UVRUN) dbt check && $(UVRUN) dbt fmt $(DBT_FMT_FLAGS) \
		&& $(UVRUN) dbt lint

# What the pre-push hook runs. Unit tests read the tested model's parents (and an
# incremental model's own table) from the warehouse, so they need a built dev DB.
# Without one, stop with the fix instead of a long dbt "relation not found" error.
market-unit:			## dbt unit tests only (pre-push hook); needs a built DB: make market
	@test -f "$(MARKET_DB)" \
		|| { echo "market-unit: no DuckDB at $(MARKET_DB). Run 'make market' once, then push again."; exit 1; }
	cd $(MARKET_DBT) && $(UVRUN) dbt test --select "test_type:unit" --profiles-dir .

# Strict static analysis needs `uv run dbt login`. Without a login dbt quietly falls
# back to baseline, and the site ships with no column lineage (the 20 Nov publish
# did). So market-docs checks the published index and fails if lineage is missing.
define LINEAGE_CHECK
import sys, duckdb
path = "$(DOCS_SITE)/info_schema/v1/dbt.column_lineage.parquet"
rows = duckdb.sql(f"select count(*) from read_parquet('{path}')").fetchall()[0][0]
if rows == 0:
    sys.exit("docs site has no column lineage: run uv run dbt login, then make market-docs")
print(f"docs site OK: {rows} column-lineage rows")
endef
export LINEAGE_CHECK

market-docs:			## Strict docs site -> docs/dbt-docs (run `make market` first); fails without lineage
	cd $(MARKET_DBT) && $(UVRUN) dbt build --write-index --static-analysis strict
	cd $(MARKET_DBT) && $(UVRUN) dbt docs generate --no-compile --output-dir $(DOCS_SITE)
	$(UVRUN) --package lj-foundations python -c "$$LINEAGE_CHECK"
