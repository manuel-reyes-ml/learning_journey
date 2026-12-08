# learning_journey — task entry points.
#
# Every task has exactly one spelling here. Hooks, CI and I all call the same
# target, so "works on my machine" and "passes in CI" cannot drift apart.
#
# `make claude-agents` is named in the banner of every generated agent file and
# in the failure message of the claude-agents-check hook — this file is what
# makes that instruction real.

UV ?= uv run
PYTHON ?= $(UV) python
PRE_COMMIT ?= $(UV) pre-commit

RECON_OUT := $(CURDIR)/data_test_recontoy
PARTICIPANTS ?= 50  # lets you run make docker-run PARTICIPANTS=200 without editing the file.

MARKET_DBT := foundations/dbt/market_rehearsal
# Published dbt docs site (GitHub Pages serves main:/docs). Absolute, because the
# dbt commands run from inside MARKET_DBT.
DOCS_SITE := $(CURDIR)/docs/dbt-docs

SPELLER := courses/cs50_harvard/code/05_data_structures/speller/py_src
CODE_PATHS := foundations scripts llm-api-smoke-test $(SPELLER)

.DEFAULT_GOAL := help

.PHONY: help sync hooks hooks-run hooks-update claude-agents claude-agents-check claude-rules \
		claude-rules-check claude-rules-list lint format test claude-gen opencode-agents \
		opencode-agents-check opencode-agents-list harness-gen harness-check docker-build docker-run \
		docker-stop docker-remove market-gen market-load market-build market dbt-check market-docs

help:  					## Show the available targets
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) \
		| awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-22s\033[0m %s\n", $$1, $$2}'

# --- environment -------------------------------------------------------------

sync:  					## Install every workspace member and every dependency group
	uv sync --all-packages --all-groups

# --- git hooks ---------------------------------------------------------------

hooks:  				## Install pre-commit into .git/hooks (pre-commit + commit-msg stages)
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

claude-rules:  			## Rebuild .claude/rules/*.md from the canonical .github/docs/prompts/rules/*.md sources.
	$(PYTHON) scripts/build_claude_rules.py

claude-rules-check:		## Fail if a generated rule file is out of date or orphaned (CI / pre-commit).
	$(PYTHON) scripts/build_claude_rules.py --check

claude-rules-list:		## Show which source maps to which rule, and whether it is path-scoped.
	$(PYTHON) scripts/build_claude_rules.py --list

claude-gen: claude-agents claude-rules  ## Regenerate both harness artifacts in one step.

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

harness-check: claude-agents-check claude-rules-check opencode-agents-check  ## Drift check for both harnesses (the same three checks pre-commit runs)

# --- quality -----------------------------------------------------------------
# Paths match the `files:` scope of the ruff hooks in .pre-commit-config.yaml.
# If one changes, change the other.

lint:					## Lint the real code paths
	$(UV) ruff check $(CODE_PATHS)

format:					## Format the real code paths
	$(UV) ruff format $(CODE_PATHS)

# --- tests -------------------------------------------------------------------
# One invocation per workspace member, on purpose. pytest reads exactly ONE
# config file per run, so a single root-level run would discard each member's
# [tool.pytest.ini_options] and collide their identically-named `tests` packages.

test:					## Run every workspace member's test suite
	$(UV) pytest llm-api-smoke-test/tests
	$(UV) pytest $(SPELLER)/tests
	$(UV) pytest foundations/tests
	$(UV) pytest scripts/tests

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

market-gen:				## Generate bars + events CSVs and the gen_manifest seed
	$(PYTHON) foundations/src/learning_journey/scripts/gen_market_seed.py

market-load:			## Load bars + events into market.duckdb (raw_market schema)
	$(UV) load-market-seed

market-build:			## dbt build from the project folder (the same folder the extension uses)
	cd $(MARKET_DBT) && $(UV) dbt build --profiles-dir .

market: 				## Full pipeline: generate -> load -> build (always in this order)
	$(MAKE) market-gen
	$(MAKE) market-load
	$(MAKE) market-build

dbt-check:				## dbt parse + dbt lint for market_rehearsal (no warehouse needed)
	cd $(MARKET_DBT) && $(UV) dbt parse && $(UV) dbt lint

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
	cd $(MARKET_DBT) && $(UV) dbt build --write-index --static-analysis strict
	cd $(MARKET_DBT) && $(UV) dbt docs generate --no-compile --output-dir $(DOCS_SITE)
	$(UV) --package lj-foundations python -c "$$LINEAGE_CHECK"
