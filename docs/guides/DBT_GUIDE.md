# dbt — Setting Up a dbt Project in a uv Repo

The transformation layer for every AE/DE repo in the portfolio (roadmap
CORRECTION 66: dbt v2 with built-in DuckDB, in Cursor with the official
extension). Written from `foundations/dbt/market_rehearsal` and the
20 Nov 2026 docs-publishing session. Every error in
[§15](#15-troubleshooting--every-error-we-hit) actually happened.

**What was run while writing this guide:**
- The YAML error messages in §15, reproduced with PyYAML 6.0.3.
- Every YAML snippet in this guide, which passes `yamllint --strict`
  (1.38.0) with the `.yamllint` proposed in `YAML_GUIDE.md` §10.
- `check-yaml` (pre-commit-hooks v6.0.0) on the `market_rehearsal` YAML files.
- The pre-commit exclusions in [§11](#11-pre-commit-for-a-dbt-project).
- The secret scans of the published site (`detect-private-key`, gitleaks 8.30.0).
- A read-through of the published Parquet files and the dbt package's build code.
- The Makefile targets, dry-run with `make -n`.

**dbt itself wasn't run**, because its download host was blocked in the
environment this was drafted in. Steps marked ⚠️ come from dbt's docs and
still need one run on your Mac. They map onto the CORRECTION 66 probe.

Companions:
- [`UV_GUIDE.md`](UV_GUIDE.md) — do this first. dbt is installed through uv.
- [`YAML_GUIDE.md`](YAML_GUIDE.md) — every dbt config file except `.sqlfluff`
  is YAML, and dbt adds one trap of its own: Jinja inside YAML.
- [`PRE_COMMIT_GUIDE.md`](PRE_COMMIT_GUIDE.md) — the hooks in
  [§11](#11-pre-commit-for-a-dbt-project) sit on top of the standard config.
- [`DEPENDENCY_UPDATE_GUIDE.md`](DEPENDENCY_UPDATE_GUIDE.md) — updating the dbt
  pin and dbt packages.

---

## Contents

1. [The mental model](#1-the-mental-model)
2. [Where dbt shows up on the roadmap](#2-where-dbt-shows-up-on-the-roadmap)
3. [One-time machine setup](#3-one-time-machine-setup)
4. [Decide the shape first — where the project lives](#4-decide-the-shape-first--where-the-project-lives)
5. [The project root — every file and why](#5-the-project-root--every-file-and-why)
6. [Project structure — folders, layers and naming](#6-project-structure--folders-layers-and-naming)
7. [Path A — A new dbt project in a new repo](#7-path-a--a-new-dbt-project-in-a-new-repo)
8. [Path B — Worked example: `market_rehearsal` in the workspace](#8-path-b--worked-example-market_rehearsal-in-the-workspace)
9. [Static analysis and `dbt login`](#9-static-analysis-and-dbt-login)
10. [Publishing the docs site to GitHub Pages](#10-publishing-the-docs-site-to-github-pages)
11. [pre-commit for a dbt project](#11-pre-commit-for-a-dbt-project)
12. [CI with dbt](#12-ci-with-dbt)
13. [Makefile targets](#13-makefile-targets)
14. [Daily command cheat sheet](#14-daily-command-cheat-sheet)
15. [Troubleshooting — every error we hit](#15-troubleshooting--every-error-we-hit)
16. [Production rules](#16-production-rules)
17. [Sources](#17-sources)

---

## 1. The mental model

A dbt project is **a folder whose root holds `dbt_project.yml`**. dbt finds
almost everything relative to that folder, which gives you the most important
rule in this guide: **run every dbt command from the project folder.**

### The files at the project root

| File | Role | Who writes it | Committed? |
|---|---|---|---|
| `dbt_project.yml` | **what the project is**: name, paths, folder-level configs | you | yes |
| `profiles.yml` | **where it connects**: adapter, database file, schema, threads | you | DuckDB + synthetic data: yes, in the project root. Real warehouse: **no**, `~/.dbt/` ([§5](#profilesyml)) |
| `.env` | local values for `env_var()` (static-analysis mode, paths, secrets) | you | **never**; commit `.env.example` instead |
| `packages.yml` | **the dbt packages you asked for** | you | yes |
| `package-lock.yml` | **the dbt packages you got**, resolved to exact versions | `dbt deps` | yes |
| `.sqlfluff` | lint rules read by `dbt lint` | you | yes |
| `target/` | compiled SQL, artifacts, the Parquet metadata index | dbt | **never** |
| `dbt_packages/`, `dbt_internal_packages/`, `logs/` | installed packages, dbt's own internals, logs | dbt | **never** |
| `*.duckdb`, `*.duckdb.wal` | the local warehouse | dbt + your loader | **never** |

It's the same split as uv: `packages.yml` / `package-lock.yml` are to dbt
packages what `pyproject.toml` / `uv.lock` are to Python packages. One file
says what you asked for, the other says what you got.

### Two distributions, one command name

dbt v2 ships as two PyPI packages:

| Package | Licence | What you get |
|---|---|---|
| **`dbt`** (the default; your pin) | dbt product licence, free | Runtime **plus** static analysis, `dbt lint`, column-level lineage, docs v2 (full), the VS Code extension |
| **`dbt-oss`** | Apache 2.0 | Runtime only: no SQL comprehension, no `dbt lint`, no extension integration |

Both install a command called `dbt`, so **they can't share an environment**.
`dbt-oss` is the CI fallback only ([§12](#12-ci-with-dbt)), and when you use it
you run it isolated through `uvx --from dbt-oss dbt`.

### Three version facts

Like `requires-python` vs `.python-version`, these are different facts. Keep
them all:

| Where | Says | Example |
|---|---|---|
| `pyproject.toml` (a `dbt` dependency group) | the **range** of dbt you install | `"dbt>=2.0.12,<2.1"` |
| `uv.lock` | the **exact** dbt you run (CLI, Makefile, CI, extension) | `2.0.12` |
| `dbt_project.yml` → `require-dbt-version` | which dbt versions **the project's code** supports | `">=2.0.0,<3.0.0"` |

The VS Code extension adds a fourth constraint: it must be compatible with the
binary it runs. dbt publishes a compatibility matrix for that.

### How the binary arrives (verified against the package source)

The `dbt` package on PyPI isn't the engine. It's a ~3 KB source package whose
build step:

1. picks the wheel for your platform from a manifest embedded in the package
   (`assets.json`),
2. downloads it from `https://public.cdn.getdbt.com/fs/wheels/`,
3. **checks its sha256 against the manifest** before installing it.

`uv.lock` hashes the source package, and the source package pins the wheel
hashes. So the chain *lockfile → source package → binary* is checked end to
end, even though the binary never touches PyPI.

Four consequences you'll meet:

- **Any `uv sync` that builds dbt needs HTTPS to `public.cdn.getdbt.com`.**
  That covers CI and Docker. After the first build, uv's cache reuses the
  wheel.
- **The download runs through the project's Python (`urllib`), not uv's TLS
  stack.** That's why the macOS certificate problem shows up here even though
  uv itself is fine ([§15](#certificate_verify_failed-on-uv-add-dbt)).
- **Wheels exist only for macOS (x86_64, arm64), Linux glibc
  (`manylinux_2_28`: x86_64, aarch64) and Windows (amd64).** No Alpine / musl.
  Docker images need a glibc base (Debian bookworm or similar).
- **The DuckDB driver is downloaded and cached the first time dbt runs.**
  First runs need network access too.

---

## 2. Where dbt shows up on the roadmap

| Project | What dbt does there | When |
|---|---|---|
| `market_rehearsal` (learning_journey) | Practice: synthetic market data, contracts, a knowledge-time test, DuckDB `ASOF JOIN` | Now |
| DataVault | The Stage-1 reconciliation buckets and Box-7 checks as tested dbt models, one unit test per rule (CORRECTION 56 §2). The public dbt slice is the narrow-search trigger (CORRECTION 54) | Stage 1 |
| AFC | Its own dbt work | Stage 2 |
| dbt AE certification | Conditional (CORRECTION 37 triggers) | — |

**What this buys you in an interview:** a tested dbt project with CI and a live
docs site with column-level lineage is the primary AE signal. The certificate
is the tiebreaker.

---

## 3. One-time machine setup

### Don't install dbt globally

No `brew install`, no `curl … install.sh`, and **don't accept the extension's
offer to install dbt.** That installer edits `~/.zshrc` and puts a second,
unpinned `dbt` on your `PATH`, which bypasses `uv.lock`. dbt lives in each
project's uv environment, like ruff.

### The VS Code / Cursor extension

1. Install **dbt** (`dbtLabsInc.dbt`). `learning_journey` already recommends it
   in `.vscode/extensions.json` and marks the two older dbt extensions as
   unwanted. **Run only one dbt extension.**
2. **Point it at the pinned binary.** In `.vscode/settings.json` (gitignored,
   because the path is per machine):
   ```json
   {
     "dbt.fusionPath": "/Users/<you>/<path>/learning_journey/.venv/bin/dbt"
   }
   ```
   `dbt.fusionPath` is the extension's setting for a dbt you installed
   yourself. Use the absolute path to the repo's `.venv`.
   ⚠️ Confirm: the extension's **Extension info** panel should show the same
   version as `uv.lock`.
3. **The Red Hat YAML extension conflicts with it.** Red Hat YAML flags valid
   dbt keys such as `static_analysis` as errors. dbt recommends disabling it
   while you work with dbt. Disable it **for this workspace only**
   (Extensions → YAML → *Disable (Workspace)*), and keep it on elsewhere for
   GitHub workflows and Compose files.
4. **Lineage renders in Cursor's Editor mode, not Agent mode.**

### Sign in once

```bash
cd foundations/dbt/market_rehearsal     # any dbt project folder
uv run dbt login                        # opens the browser; free account, no card
uv run dbt login status                 # should report you as signed in
```

The login is shared by the CLI and the extension. **Strict static analysis
needs it**: without a login, strict quietly drops back to baseline
([§9](#9-static-analysis-and-dbt-login)). You stay signed in as long as you
use dbt at least once every 7 days.

### macOS certificates (first install only)

The dbt download uses Python's `urllib`. If you see `CERTIFICATE_VERIFY_FAILED`,
run `Install Certificates.command` once from the Python 3.14 folder in
Applications ([`UV_GUIDE.md` → SSL](UV_GUIDE.md#ssl-certificate_verify_failed)).
**Never** disable verification.

---

## 4. Decide the shape first — where the project lives

| Repo type | Where `dbt_project.yml` goes | Why |
|---|---|---|
| **Python + dbt flagship** (DataVault, PostCheck) | `dbt/` at the repo root, next to `src/` | Python owns generation, ingestion and the row-level contract; dbt owns the business rules (CORRECTION 56 §2). Two trees, two toolchains, one repo |
| dbt-only repo | the repo root | Nothing else competes for the root |
| Learning workspace | `foundations/dbt/<project>/` | Inside the workspace member whose dependency group installs dbt ([§8](#8-path-b--worked-example-market_rehearsal-in-the-workspace)) |

**Default to `dbt/` for anything that will be a portfolio flagship.** A
reviewer opening the repo sees `src/` (Python), `dbt/` (models) and `tests/`
as separate, named layers.

### Why every command runs from the project folder

Three things depend on the folder you run dbt from:

1. **`.env` is loaded only from the current directory.** Run from anywhere else
   and your `.env` values are silently ignored.
2. **`profiles.yml` lookup in v2** is: the `--profiles-dir` flag, then the
   **project root**, then `~/.dbt/`. dbt v1's `DBT_PROFILES_DIR` variable and
   "current directory" lookup don't exist in v2.
3. **In a uv workspace, `uv run` picks the member from the current directory**
   ([`DEPENDENCY_UPDATE_GUIDE.md` §9](DEPENDENCY_UPDATE_GUIDE.md#9-adding-a-new-dependency-to-a-member)).
   From `foundations/dbt/market_rehearsal`, that's `lj-foundations`, the member
   whose `dbt` group installs dbt.

So the Makefile spells every dbt task as `cd <project> && uv run dbt …`, and the
extension does the same thing implicitly.

---

## 5. The project root — every file and why

Examples use DataVault's names. In `market_rehearsal`, read
`market_rehearsal` wherever you see `datavault`.

### `dbt_project.yml`

```yaml
name: datavault                 # lowercase + underscores; becomes the key under models:/seeds:
profile: datavault              # must equal the top-level key in profiles.yml
version: "1.0.0"
# Which dbt versions this project's code supports. Quoted, no space after >=.
# A major-version range: the exact version is uv.lock's job, not this file's.
require-dbt-version: ">=2.0.0,<3.0.0"

model-paths: ["models"]
seed-paths: ["seeds"]
test-paths: ["data-tests"]      # not "tests": the repo's Python tests/ is one level up (§6)
macro-paths: ["macros"]
snapshot-paths: ["snapshots"]
analysis-paths: ["analyses"]
clean-targets: ["target", "dbt_packages"]

models:
  datavault:                    # must match name: exactly (see below)
    # Strict locally (.env), baseline in CI (unset). §9.
    +static_analysis: "{{ env_var('DBT_ENV_STATIC_ANALYSIS', 'baseline') }}"
    staging:
      +materialized: view       # building blocks: cheap, always fresh, never queried by BI
      +schema: staging          # -> <target schema>_staging
    # Uncomment with the FIRST intermediate model: v2 errors on a config
    # path that matches no models.
    # intermediate:
    #   +materialized: view
    #   +schema: intermediate
    marts:
      +materialized: table      # what consumers read
      +schema: marts

seeds:
  datavault:
    +schema: raw                # lookup tables sit next to the source data they decode
```

Why each piece:

- **`+` prefix:** marks a config, as opposed to a folder name. `staging:` is a
  folder; `+materialized:` is a setting.
- **The key under `models:` must match `name:`.** v2 enforces the language
  spec at parse time and **errors** on config paths that match nothing. A typo
  here is an error, not a silent no-op.
- **Quote every Jinja expression.** Unquoted, `{{ … }}` is a YAML flow mapping
  and the file doesn't parse
  ([§15](#parsererror-expected--or--but-got-scalar)).
- **Quote `require-dbt-version`.** An unquoted `>=` starts a YAML block scalar
  ([§15](#scannererror-expected-chomping-or-indentation-indicators)), and dbt
  also rejects a space after the operator. dbt warns against unbounded upper
  limits, which is why the range stops at `<3.0.0`.
- **Folder-level configs, not per-model ones.** Set materializations and
  schemas by folder here. A `{{ config() }}` block in a model is for the
  exception, and it wins over this file.
- **`+schema` per folder** puts each layer in its own schema
  (`dbt_mreyes_staging`, `dbt_mreyes_marts`), so the warehouse mirrors the
  folders ([§6](#folders--warehouse-schemas)).
- **`intermediate:` stays commented out until the folder has a model.** dbt's
  own example notes the block is unused until you add the folder, and v2
  treats an unused config path as an error, not a warning.

### `profiles.yml`

```yaml
datavault:
  target: dev                   # default target; `--target prod` switches
  outputs:
    dev:
      type: duckdb
      # Path from the environment, with a local default.
      # Docker / CI override DV_DUCKDB_PATH; nothing to set locally.
      path: "{{ env_var('DV_DUCKDB_PATH', 'datavault.duckdb') }}"
      schema: dbt_mreyes        # personal dev schema, dbt_<you> convention
      threads: 4
    prod:
      type: duckdb
      path: "{{ env_var('DV_DUCKDB_PATH', 'datavault.duckdb') }}"
      schema: analytics         # the name consumers read
      threads: 4
```

**Where it lives:**

- **In the project root, committed**, only while the profile holds **no
  credentials**: DuckDB on synthetic data. dbt lists project-root profiles as
  right for self-contained demo projects, Docker and CI.
- **In `~/.dbt/profiles.yml`** (dbt's recommended location) the day a profile
  needs a credential: Snowflake, MotherDuck, anything real. Credentials then
  come from `env_var()`, with values in `.env` or the shell. **A credential
  never appears as a literal in a committed file.**

**DuckDB fields:** `type`, `path` (a file, a MotherDuck `md:` string or
`:memory:`), `schema` (defaults to `main`), `threads`, and optionally
`extensions` / `settings`. **The DuckDB driver bundled with dbt v2 can't load
extensions** (`httpfs`, `parquet`, `spatial`). To use them, install the DuckDB
driver separately with `dbc`, and dbt picks it up first. DataVault doesn't
need any: Python loads the files, dbt reads tables.

**Relative paths:** run dbt from the project folder ([§4](#4-decide-the-shape-first--where-the-project-lives))
so `datavault.duckdb` always lands in the same place.

### `.env` and `.env.example`

```bash
# .env — gitignored. Loaded ONLY when dbt runs from this folder.
DBT_ENV_STATIC_ANALYSIS=strict
```

```bash
# .env.example — committed. Same keys, safe values, one comment each.
# Static-analysis mode: strict needs `dbt login`; unset/baseline in CI.
DBT_ENV_STATIC_ANALYSIS=strict
# Optional: override the DuckDB file location (Docker sets /data/datavault.duckdb).
# DV_DUCKDB_PATH=datavault.duckdb
```

- **Shell beats `.env`.** `DBT_ENV_STATIC_ANALYSIS=baseline make …` overrides
  the file for one run, which is how you build an A/B comparison
  ([§9](#9-static-analysis-and-dbt-login)).
- **The extension reads the same `.env`**, so the CLI and the editor agree on
  the mode without touching `~/.zshrc`.
- **`.env.example` is documentation that can't go stale silently.** A new
  clone copies it to `.env` and knows every variable the project reads.

### `packages.yml` and `package-lock.yml`

Add packages only when a model needs one. Most projects start with none.

```yaml
# packages.yml
packages:
  - package: dbt-labs/dbt_utils
    version: [">=1.4.0", "<2.0.0"]   # range here; exact version in package-lock.yml
```

```bash
uv run dbt deps                      # installs into dbt_packages/, writes package-lock.yml
git add packages.yml package-lock.yml
```

- **Commit `package-lock.yml`.** It records the exact versions, including
  commit SHAs. `dbt deps` installs from it until you run
  `dbt deps --upgrade`. Same contract as `uv.lock`.
- **Only v2-compatible packages.** The package hub marks them with a
  *v2 compatible* badge, which means their `require-dbt-version` includes
  `2.0.0`. `dbt_utils` 1.4.x is compatible. An incompatible package shows up
  as warning `dbt1065` ([§15](#dbt1065--a-package-requires-a-different-dbt-version)).
- **`packages.yml`, not `dependencies.yml`,** unless you add cross-project
  references later.

### `.sqlfluff`

```ini
[sqlfluff]
templater = dbt
dialect = duckdb
```

- `dbt lint` and `dbt format` read SQLFluff's config file and rule codes, but
  they **only support the `dbt` templater**. Without the line above, every run
  prints a warning.
- `dbt lint` uses the **nearest** `.sqlfluff`, so one at the project root
  covers every model.
- It isn't identical to SQLFluff: results can differ, and layout rules such as
  `LT02` are a known difference. Treat `dbt lint` as the source of truth; it's
  also what CI runs.
- **Config lives in this file, never in hook or CI `args:`**, the same rule
  as ruff and yamllint.

### `.gitignore` (project folder)

```gitignore
target/
dbt_packages/
dbt_internal_packages/
logs/
.env
*.duckdb
*.duckdb.wal
```

This is exactly `market_rehearsal`'s file. `.env.example` isn't matched, so it
stays committable.

### Folders

The folders inside the project root (`models/`, `seeds/`, `data-tests/`, …)
and their naming rules have their own section: [§6](#6-project-structure--folders-layers-and-naming).

---

## 6. Project structure — folders, layers and naming

The reference is dbt's guide *How we structure our dbt projects*, checked on
21 Nov 2026. Its current version uses the current Jaffle Shop repo as its
example and adds a page on mapping folders to warehouse schemas.

The guide has one idea it treats as universal: data moves from
**source-conformed** (shaped by the systems that produced it) to
**business-conformed** (shaped by your definitions), and the folders show that
journey. Everything else is a default you may change, **as long as you write
down how and why** (in `dbt/README.md`).

### The reference tree, checked against the current guide

| Reference line | Verdict | What dbt's current guide says |
|---|---|---|
| `staging/` grouped by source system | ✅ | One subfolder per source system. Not by loader (Fivetran, Stitch, custom), not by business area |
| `stg_stripe__payments.sql` sitting directly in `staging/` | ⚠️ | The comment says "grouped by source", but the file isn't in a source folder. It belongs in `staging/stripe/`. A flat `staging/` is only for a single-source project, like the current Jaffle Shop |
| `stg_stripe__payments.sql` | ✅ | `stg_[source]__[entity]s`: double underscore between source and entity, entity plural |
| `intermediate/finance/` | ✅, but optional | Business-area subfolders are right. The current Jaffle Shop has no intermediate layer at all. Add one when a mart gets hard to read (more than ~4–5 joined concepts) |
| `int_payments_pivoted_to_orders.sql` | ✅ | `int_[entity]s_[verb]s`. This exact file was the guide's example before it was rewritten |
| `marts/finance/` grouped by "end-user team" | ⚠️ | Group by department or area of concern, and only once you have ~10 marts. Teams share one definition: `finance_orders` next to `marketing_orders` is an anti-pattern |
| `fact_orders.sql` | ❌ | dbt names marts by entity in plain English: `orders.sql`. With Kimball prefixes the convention is `fct_` / `dim_`; nobody uses `fact_` |
| *(not shown)* | ❌ | No YAML files, no sources file, none of the other folders, no folder-to-schema mapping |

### The full tree (DataVault example)

Source names are examples. Use the real systems behind your synthetic data.

```
dbt/
├── README.md                            # conventions + every deviation from dbt's guide, and why
├── dbt_project.yml
├── profiles.yml
├── packages.yml, package-lock.yml       # only once a model needs a package
├── .sqlfluff, .env.example, .gitignore
├── analyses/
│   └── audit_legacy_vs_dbt__reconciliation.sql
├── data-tests/
│   ├── generic/
│   │   └── test_<rule>.sql              # reusable test definitions
│   └── assert_<business_rule>.sql       # singular tests across several models
├── macros/
│   ├── _macros.yml                      # purpose + arguments of every macro
│   └── <macro>.sql
├── models/
│   ├── staging/                         # source-conformed: one folder per source system
│   │   ├── relius/
│   │   │   ├── _relius__sources.yml
│   │   │   ├── _relius__models.yml
│   │   │   ├── base/                    # only if staging a concept needs a join
│   │   │   ├── stg_relius__distributions.sql
│   │   │   └── stg_relius__participants.sql
│   │   └── matrix/
│   │       ├── _matrix__sources.yml
│   │       ├── _matrix__models.yml
│   │       └── stg_matrix__payments.sql
│   ├── intermediate/                    # business-conformed, never exposed to consumers
│   │   └── reconciliation/
│   │       ├── _int_reconciliation__models.yml
│   │       └── int_distributions_joined_to_payments.sql
│   └── marts/                           # what consumers read; flat until ~10 marts
│       ├── _marts__models.yml
│       ├── fct_distribution_reconciliations.sql
│       └── dim_plans.sql
├── seeds/
│   ├── _seeds.yml
│   └── distribution_codes.csv           # lookup tables only, never source data
└── snapshots/
```

### The layers at a glance

| Layer | Subfolders by | File name | Materialized | Schema | Does / doesn't |
|---|---|---|---|---|---|
| **Sources** (YAML only) | source system | `_[source]__sources.yml` | not built; dbt only reads them | `raw` | Declares the raw tables, their freshness and source tests |
| **Staging** | source system | `stg_[source]__[entity]s` | view | `staging` | ✅ rename, cast, basic computations, categorize. ❌ joins, ❌ aggregations. The **only** layer that calls `source()`, with exactly one model per source table |
| **Base** (inside `staging/<source>/base/`) | — | `base_[source]__[entity]s` | view | `staging` | Only when staging a concept needs a join: a deletes table, or a union of identically shaped sources |
| **Intermediate** | business area | `int_[entity]s_[verb]s` | view (or ephemeral) | `intermediate` | Re-grain, join 4–6 concepts, isolate complex logic. ❌ exposed to end users |
| **Marts** | department, past ~10 marts | entity name (`orders`), or `fct_`/`dim_` ([below](#naming-marts-dbts-default-vs-kimball)) | table; incremental when it gets slow to build | `marts` | One entity per mart, at its grain, wide and denormalized. ❌ time rollups (`orders_per_day` is a metric). ~4–5 concepts per mart at most. Mart → mart is allowed, with care |

Three rules the table can't show:

- **Push "always" transformations upstream.** If every model downstream wants
  dollars instead of cents, convert once in staging. That's the test for
  whether something belongs in staging: it's wanted everywhere, and it
  removes repeated code.
- **Narrow the DAG, widen the tables.** Up to the marts, the DAG should narrow
  like an arrowhead. Many arrows *into* a model are fine; many arrows *out*
  of a pre-mart model are a warning sign.
- **The mart materialization ladder.** Start as a view. Make it a table when
  *querying* it gets slow. Make it incremental only when *building* it gets
  slow. Don't default marts to incremental.

### YAML files: one per folder

- **`_[directory]__models.yml` per folder** for model properties and tests,
  plus **`_[source]__sources.yml`** in each staging source folder. This is
  dbt's primary recommendation, and `market_rehearsal`'s staging folder
  already does it.
- **The leading underscore** sorts the YAML to the top of the folder, and the
  directory name in the file name makes fuzzy-finding fast.
- **Doc blocks** go in `_[directory]__docs.md` in the same folder.
- **One YAML per model** (what the current Jaffle Shop example does) is the
  accepted alternative; dbt marks it ⚠️ because of the extra files. Pick one
  style and use it everywhere.
- **Unit tests are YAML under `models/`**, next to the model they test. dbt
  only accepts unit test definitions under `model-paths`, never in the tests
  folder. That's where DataVault's "one unit test per rule" (CORRECTION 56 §2)
  lives.

### The other folders

| Folder | Use it for | Not for |
|---|---|---|
| `seeds/` | Lookup tables no source system has: code maps, plan-type mappings | Loading source data. Python (DataVault's ingestion) or an EL tool loads that |
| `data-tests/` | Singular tests that check several models together; reusable generic tests in `data-tests/generic/` | Column checks on one model; those are generic tests in the model's YAML |
| `analyses/` | Version-controlled audit queries, typically with `dbt-audit-helper` | Anything a consumer reads |
| `macros/` | Transformations you'd otherwise repeat; document each in `_macros.yml` | One-off logic |
| `snapshots/` | Type 2 history for sources that overwrite rows in place | — |

**Why `data-tests/`, not dbt's default `tests/`:** in a flagship, the repo
root already has Python's `tests/`. A second `tests/` inside `dbt/` invites
running the wrong suite. The current Jaffle Shop uses `data-tests/` too. Set
`test-paths: ["data-tests"]` ([§5](#dbt_projectyml)).

**`analyses/` is DataVault's migration tool.** dbt's main use for this folder
is `dbt-audit-helper` queries that compare an old system's output with the new
dbt models. That's the Track A → Track B move exactly: check the pandas
pipeline's output against the dbt marts, row by row, before retiring the old
code. A passing audit query is migration evidence.

### Folders → warehouse schemas

Set `+schema` per folder in `dbt_project.yml`. dbt joins it to the target
schema as `<target_schema>_<custom_schema>`, so development and production
never write to the same place:

| Folder | `+schema` | `dev` target (`dbt_mreyes`) | `prod` target (`analytics`) |
|---|---|---|---|
| `models/staging/` | `staging` | `dbt_mreyes_staging` | `analytics_staging` |
| `models/intermediate/` | `intermediate` | `dbt_mreyes_intermediate` | `analytics_intermediate` |
| `models/marts/` | `marts` | `dbt_mreyes_marts` | `analytics_marts` |
| `seeds/` | `raw` | `dbt_mreyes_raw` | `analytics_raw` |

- **In DuckDB** these are schemas inside the one `.duckdb` file.
- **For plain `marts` in production** (not `analytics_marts`), use dbt's
  built-in `generate_schema_name_for_env` pattern. Don't edit the default macro
  to drop the target prefix everywhere, or development runs write into
  production's schemas.
- **Medallion vocabulary for interviews:** bronze = sources in `raw`,
  silver = staging + intermediate, gold = marts. Same folders; dbt says you
  don't need a different layout.

### Naming marts: dbt's default vs Kimball

dbt Labs itself uses both conventions, so this is a decision, not a fact:

| | dbt's structure guide (default) | Kimball / dimensional |
|---|---|---|
| Names | `orders`, `customers` | `fct_orders`, `dim_customers` |
| Shape | One wide, denormalized table per entity | Facts (events and measures) plus shared dimensions (descriptive) |
| Who uses it | The current Jaffle Shop | dbt Labs' `dbt-project-evaluator` package (its naming rule expects `fct_`/`dim_` on marts), and many production teams |

**Recommendation for DataVault: Kimball prefixes, recorded in `dbt/README.md`
as a deliberate deviation.** Reconciliation is naturally a fact (one row per
distribution, with its bucket and amounts) joined to shared dimensions (plans,
distribution codes). The prefixes tell a hiring manager "dimensional
modeling" before they open a file, and they connect to the Kimball reading
map. Keep facts wide where it helps, by denormalizing plan attributes onto the
fact; that part of dbt's advice still applies.

Either way: **never `fact_`**, and never the same concept built twice for two
teams.

### Applying it to `market_rehearsal` (status on 1 Dec 2026)

| Finding | Rule it broke | Status |
|---|---|---|
| `stg_market__session_opens` selected from `stg_market__bars`, not from a source | Staging is the only layer that calls `source()`, one model per source table | ✅ **Done:** moved to `intermediate/market/int_bars_mapped_to_session_opens.sql` with its own `_int_market__models.yml` |
| `models/marts/market/` had no YAML, so neither mart had tests or docs | Every folder gets `_[directory]__models.yml`, and marts are what consumers read | ✅ **Done:** `_market__models.yml` with contracts, a grain test (`unique` on `ticker \|\| '\|' \|\| session_date`) and a unit test for the entry-session logic |
| No `+schema` per folder | Folders → schemas | ✅ **Done:** `staging`, `intermediate`, `marts` and `raw`, plus a custom `generate_schema_name` that gives plain names in `prod` |
| Mart names `fct_market__rvol`, `fct_market__event_entries` | The double underscore separates a *source* from an entity; marts are business-conformed | ⏳ **Pending:** `fct_relative_volumes`, `fct_event_entries`. Low priority for a practice project |
| Two marts inside `marts/market/` | Subfolders only past ~10 marts | Optional: flatten to `marts/`. One domain folder is harmless |

Beyond the guide's baseline, the project also adds **groups and access
levels**: every model is in the `market` group, staging and intermediate are
`private`, and marts are `public`. Only models in the same group can `ref()`
a private model, and public models are the ones to put contracts on.

---|---|---|
| `stg_market__session_opens` selects from `stg_market__bars`, not from a source | Staging is the only layer that calls `source()`, one model per source table | **Best:** make `session_open_at` a column of `stg_market__bars`. It's a basic computation at the same grain, which is exactly what staging is for. Point the ASOF join at `stg_market__bars`. **Or** move it to `intermediate/market/int_bars_mapped_to_session_opens.sql` |
| `models/marts/market/` has no YAML: neither mart has tests or docs | Every folder gets `_[directory]__models.yml`, and marts are what consumers read | Add `_market__models.yml` with a grain test per mart (`unique` on the columns that make a row unique) and `not_null` on the keys |
| Mart names `fct_market__rvol`, `fct_market__event_entries` | The double underscore separates a *source* from an entity; marts are business-conformed | `fct_relative_volumes`, `fct_event_entries`, or no prefix if you choose dbt's default |
| No `+schema` per folder | Folders → schemas | Add `+schema: staging` and `+schema: marts` (and `intermediate` with its first model) |
| Two marts inside `marts/market/` | Subfolders only past ~10 marts | Optional: flatten to `marts/`. One domain folder is harmless |

---

## 7. Path A — A new dbt project in a new repo

For DataVault or any new flagship. The repo is already on uv
([`UV_GUIDE.md` Path A](UV_GUIDE.md#3-path-a--starting-a-new-repo)) with hooks
([`PRE_COMMIT_GUIDE.md` §5](PRE_COMMIT_GUIDE.md#5-adopting-hooks-in-a-repo)).

### Step 1 — Install dbt into a dependency group

```bash
uv add --group dbt "dbt>=2.0.12,<2.1"
```

Then fold the group into `dev`, so `uv sync` and `uv run` install it:

```toml
[dependency-groups]
dbt = ["dbt>=2.0.12,<2.1"]
dev = [{include-group = "dbt"}, "ruff>=0.16,<1"]
```

- **A dependency group, not `[project.dependencies]`.** Your Python code
  never imports dbt, so installing your package shouldn't install it.
- **Not `uv tool install`, even though dbt is an application.** Like ruff, the
  exact version is part of the project's contract. Two dbt versions can
  compile the same model differently, and CI, the Makefile and the extension
  must all run the version in `uv.lock`.
- **A minor ceiling (`<2.1`), written by hand.** dbt 2.0.0 shipped on
  14 Sep 2026, followed by six patch releases in its first week and 2.0.12 on
  16 Nov. A new engine moving that fast earns the tighter bound (`--bounds minor` territory
  in [`DEPENDENCY_UPDATE_GUIDE.md` §6](DEPENDENCY_UPDATE_GUIDE.md#6-step-3--triage-pick-the-version-and-the-range)).
  Write it as a floor and ceiling, not `==2.0.*`. It's the same range, but the
  floor names the version you actually tested.

Verify:

```bash
uv run dbt --version     # starts with 2.0
uv run which dbt         # → <repo>/.venv/bin/dbt — the pinned one, not ~/.local/bin
```

### Step 2 — Create the skeleton by hand

```bash
mkdir -p dbt/{models/staging,models/marts,seeds,data-tests/generic,macros,snapshots,analyses}
cd dbt
```

Write the root files from [§5](#5-the-project-root--every-file-and-why):
`dbt_project.yml`, `profiles.yml`, `.sqlfluff`, `.gitignore`, `.env.example`.
Then `cp .env.example .env`.

Start with `staging/` and `marts/` only, the same as the current Jaffle Shop.
Create `intermediate/` with its first model, and uncomment its block in
`dbt_project.yml` in the same commit ([§6](#6-project-structure--folders-layers-and-naming)).
Add a `dbt/README.md` listing your conventions and every deviation from dbt's
guide, starting with the mart naming choice.

**Why not `dbt init`?** `dbt init` asks questions, writes a profile to
`~/.dbt/` by default and adds example models you then delete. For a flagship,
writing six known files is faster to review and has no leftovers. Use
`dbt init` when exploring.

### Step 3 — Verify in order

Each command checks one more layer, so the first failure tells you which layer
is wrong:

```bash
uv run dbt debug         # ⚠️ 1. profile found, DuckDB reachable
uv run dbt parse         # ⚠️ 2. every YAML and Jinja file is valid; no warehouse needed
uv run dbt build         # ⚠️ 3. models + seeds + tests + contracts, in DAG order
uv run dbt lint          # ⚠️ 4. SQL style against .sqlfluff
uv run dbt login status  # 5. signed in, so strict mode from .env really is strict
```

**`dbt build`, not `dbt run`.** `build` runs each model's tests right after
the model, in DAG order, so a failing test stops everything downstream of it.
`run` builds models and checks nothing.

### Step 4 — Wire the Makefile, hooks and CI

[§13](#13-makefile-targets), [§11](#11-pre-commit-for-a-dbt-project),
[§12](#12-ci-with-dbt).

### Step 5 — Commit in layers

```bash
git add pyproject.toml uv.lock
git commit -m "build(dbt): add dbt group pinned to 2.0.x"

git add dbt/
git commit -m "feat(dbt): scaffold dbt project with DuckDB profile"

git add Makefile .pre-commit-config.yaml .github/workflows/ci.yml
git commit -m "ci(dbt): build and lint the dbt project in hooks and CI"
```

---

## 8. Path B — Worked example: `market_rehearsal` in the workspace

Findings from reading the repo on 20 Nov 2026.

### What's there now

Read from `main` on 1 Dec 2026:

- `foundations/pyproject.toml` declares `dbt = ["dbt==2.0.*"]` as a dependency
  group, folded into `dev` with `{ include-group = "dbt"}`. `uv.lock` holds
  **dbt 2.0.12**.
- The project is `foundations/dbt/market_rehearsal/`, with `profiles.yml`
  committed in the project root (DuckDB, `env_var('LJ_MARKET_DB', …)`, no
  credentials) and its own `.gitignore` (which already covers `site_*/`).
- **All three layers:** `staging/market/` (sources + models with enforced
  contracts), `intermediate/market/` and `marts/market/`. Each folder has its
  own YAML; the marts have contracts, grain tests and a unit test.
- **Folder defaults in `dbt_project.yml`:** materialization, `+schema`,
  `+access` and DAG colours per layer, the
  `+static_analysis: "{{ env_var('DBT_ENV_STATIC_ANALYSIS', 'baseline') }}"`
  switch, a `market` group (`models/_groups.yml`) and a `maturity` scale in
  `+meta`.
- **Macros:** a custom `generate_schema_name` (dev `dbt_mreyes_<layer>`,
  prod plain `<layer>`), `grant_select`, `clean_stale_models` and `to_price`.
  The two that send SQL (`grant_select`, `clean_stale_models`) return early
  unless `execute` is true, so `dbt parse` never runs them.
- **Six singular tests** in `tests/`, one seed (`gen_manifest`) and an
  `analyses/inspect.sql` helper.
- **`packages.yml`** with `dbt_utils`, and `package-lock.yml` committed (1.4.1).
- The Makefile runs the pipeline as `market-gen → market-load → market-build`,
  with `market-build` doing `cd $(MARKET_DBT) && uv run dbt build --profiles-dir .`.
- The docs site is published at `docs/dbt-docs/` ([§10](#10-publishing-the-docs-site-to-github-pages)).

### Why `uv run dbt` works from that folder

`foundations/dbt/market_rehearsal` sits inside `foundations/`, so `uv run`
selects the `lj-foundations` member. That member's `dev` group includes the
`dbt` group, so the pinned dbt is installed. Run the same command from the repo
root and uv selects the root project, which has no dbt.

### Decisions recorded

- **`--profiles-dir .` stays,** even though v2 already searches the project
  root second. It's explicit and costs nothing.
- **`tests/`, not `data-tests/`.** The `data-tests/` rule in [§6](#the-other-folders)
  is for flagships, where Python's `tests/` sits at the repo root. Here the
  dbt project is three folders deep, so there's nothing to confuse it with.
- **Static analysis is driven by the env var,** not a CLI flag
  ([§9](#9-static-analysis-and-dbt-login)).
- **A custom `generate_schema_name` instead of dbt's default.** Production
  gets plain schema names, development stays prefixed per developer, and an
  empty schema fails at compile time.

### Gaps to close (status on 1 Dec 2026 — proposed, not applied)

| Gap | Fix | Why |
|---|---|---|
| Pin written as `dbt==2.0.*` | `uv add --package lj-foundations --group dbt "dbt>=2.0.12,<2.1"` | Same range, but follows "never `==` in `pyproject.toml`" and names the tested floor |
| `dbt_utils` range is `">=1.3.0"`: no ceiling, and a floor below the locked 1.4.1 | `version: [">=1.4.1", "<2.0.0"]` | A tested floor and a next-major ceiling ([`DEPENDENCY_UPDATE_GUIDE.md` §7g](DEPENDENCY_UPDATE_GUIDE.md#7g-dbt--the-engine-pin-and-dbt-packages)) |
| No `require-dbt-version` | Add `require-dbt-version: ">=2.0.0,<3.0.0"` | States the project's supported range in the project itself |
| No `.sqlfluff` | Add the two-line file from [§5](#sqlfluff) | `dbt lint` warns on every run without `templater = dbt` |
| No `.env.example` | Add one (`DBT_ENV_STATIC_ANALYSIS`, `LJ_MARKET_DB`) | A new clone knows every variable the project reads |
| Comment typos | `profiles.yml`: "Swtich" → "Switch". `dbt_project.yml`: "db_mreyes_…" → "dbt_mreyes_…", and the intermediate comment should read `dbt_mreyes_intermediate` / `intermediate` | The comments describe the schemas the macro actually builds |
| Mart names with `__` | [§6 → Applying it to `market_rehearsal`](#applying-it-to-market_rehearsal-status-on-1-dec-2026) | Low priority |
| 14 `yamllint` findings in the dbt YAML | Rewrite the wrapped unit-test rows as block mappings, and align two comments ([`YAML_GUIDE.md` §10](YAML_GUIDE.md#10-linting--check-yaml-vs-yamllint)) | Needed before a `yamllint --strict` hook |
| `grant_select` and `clean_stale_models` aren't in `_macros.yml` | Add an entry for each: purpose and arguments | Every macro gets documented ([§6](#the-other-folders)) |
| No `market-docs` / `dbt-check` targets | [§13](#13-makefile-targets) | One spelling for the publish step, the hook and CI |
| No dbt hook or CI job | [§11](#11-pre-commit-for-a-dbt-project), [§12](#12-ci-with-dbt) | CORRECTION 66 probe items (e) and (g) |

### Adding a second dbt project to the workspace

Copy the folder pattern (`foundations/dbt/<new_project>/`), give it its own
profile name and DuckDB file, add a `<NAME>_DBT := …` variable and its targets
to the Makefile, and extend the hook's `files:` regex. The dbt pin is shared,
because the whole workspace has one `uv.lock`.

---

## 9. Static analysis and `dbt login`

### The three modes

| Mode | What it does | Needs |
|---|---|---|
| `off` | Renders Jinja and runs the SQL. No analysis | — |
| **`baseline`** (default) | Checks every model's SQL is valid | nothing |
| **`strict`** | Infers every column's type, catches type and function errors before the warehouse sees the SQL, builds column-level lineage | **`dbt login`**. Without a login, strict quietly falls back to baseline |

`off` cascades: every model downstream of an `off` model also loses analysis
and column lineage.

### The pattern: strict in development, baseline in deployment

This is dbt's documented pattern, and it's already in `market_rehearsal`:

```yaml
models:
  market_rehearsal:
    +static_analysis: "{{ env_var('DBT_ENV_STATIC_ANALYSIS', 'baseline') }}"
```

- **Locally:** `DBT_ENV_STATIC_ANALYSIS=strict` in `.env`. The CLI (run from
  the project folder) and the extension both read it.
- **CI:** leave it unset, so you get baseline, which needs no login. Turn on
  strict in CI only after a service token is proven to work there (probe
  item g).
- **Project config, not the CLI flag.** `dbt docs generate` runs its own
  compile. With strict in the project config, that compile is strict too. With
  strict only as a flag on an earlier command, you'd have to export with
  `--no-compile` or lose the lineage ([§15](#column-lineage-disappeared-after-dbt-docs-generate)).

### Prove strict is really on

1. `uv run dbt login status` must report you as signed in.
2. **A/B the site.** Build twice, changing only the mode, and compare a column
   you never documented in YAML: present with a type in strict, missing in
   baseline.
   ```bash
   DBT_ENV_STATIC_ANALYSIS=baseline uv run dbt docs generate --output-dir site_baseline
   DBT_ENV_STATIC_ANALYSIS=strict   uv run dbt docs generate --output-dir site_strict
   python -m http.server 8001 --directory site_baseline   # and 8002 for site_strict
   ```
3. **From the CLI:** `uv run dbt compile --generate-info-schema`, then
   `uv run dbt show --info column_lineage` should return rows.
4. **Plant a type error** on a throwaway branch
   (`select sum(order_date) from {{ ref(...) }}`). `dbt compile` should fail
   under strict and pass under baseline.

Add `site_*/` to `.gitignore` so A/B sites never get committed.

---

## 10. Publishing the docs site to GitHub Pages

### What `dbt docs generate` produces in v2

There's no `manifest.json` + `catalog.json` page any more. You get a static
single-page app (`index.html`, `assets/`) plus a **Parquet index** that the
browser queries with DuckDB-WASM. Any static file host can serve it, and it
needs no server-side code.

### The flow that worked (20 Nov 2026)

Your Pages source is **Deploy from a branch → `main` → `/docs`**. The portfolio
`index.html` and `roadmap.html` live in `docs/`, so the dbt site goes in a
subfolder:

```bash
make market-docs        # proposed target, §13 — or by hand:
# cd foundations/dbt/market_rehearsal
# DBT_ENV_STATIC_ANALYSIS=strict uv run dbt docs generate --output-dir <repo>/docs/dbt-docs

python -m http.server 8000 --directory docs   # preview at http://localhost:8000/dbt-docs/
git add docs/dbt-docs
git commit -m "docs: publish dbt Docs v2 site (strict static analysis)"
git push
```

Live at `https://manuel-reyes-ml.github.io/learning_journey/dbt-docs/`.

**Three things made it work:**

1. **`docs/.nojekyll`.** Without it, GitHub runs Jekyll over `docs/`, and Jekyll
   treats `{% … %}` in your Markdown (dbt Jinja in the activation plans) as its
   own template language. The build fails and nothing new deploys, so the new
   URL returns 404 while the old pages keep working
   ([§15](#404-on-github-pages-after-pushing-the-site)).
2. **Per-hook pre-commit excludes for `docs/dbt-docs/`** ([§11](#11-pre-commit-for-a-dbt-project)).
   The site is generated, so the fixers mustn't touch it and its 1.4 MB
   JavaScript bundle mustn't trip the size check.
3. **A local HTTP server for previews.** Opening `index.html` from Finder
   (`file://`) usually breaks the browser's data reads.

**Why the strict mode is set explicitly in the publish step** even though
`.env` already says strict: if `.env` is missing on a fresh clone, the site
would otherwise publish in baseline without lineage, and nothing would warn
you.

### What the site publishes (verified by reading the Parquet files)

The site ships every table in its index (`info_schema/v1/`), including:

| Table | Contains |
|---|---|
| `dbt.models`, `dbt.analyses` | Raw SQL of every model and analysis |
| `dbt.project` | dbt version, adapter, **git SHA and branch** |
| `dbt_rt.invocations`, `dbt_rt.run_results` | Your run history: commands, timings, git SHAs |
| `dbt.project_env_vars` | Env var **names** only (`DBT_ENV_STATIC_ANALYSIS`), not values |
| `dbt_rt.adapter_queries` | A query log: **empty** in your build, but its columns are built to hold query SQL |

**Rule: publish only sites built on synthetic data.** Anything a query or seed
touched can end up in that index. A site built against real participant data
is a disclosure, not documentation.

### Long term

The docs site is committed because Pages serves from `main`. When DataVault
ships, publish its site from CI on merge
(`actions/upload-pages-artifact` + `actions/deploy-pages`) instead of
committing it. That depends on CI being able to run strict
([§12](#12-ci-with-dbt)).

---

## 11. pre-commit for a dbt project

### What the standard config already does for dbt

- **`check-yaml`** parses every dbt YAML file. All five `market_rehearsal` YAML
  files pass it. It catches unquoted Jinja and tabs, though not dbt-specific
  mistakes; `dbt parse` does those.
- **`detect-private-key` and `gitleaks`** scan everything, including the
  generated site. Both pass on the 355-file `docs/dbt-docs/` (verified), so
  there's no reason to exclude it from them.

### The generated site: exclude per hook, never at the top level

```yaml
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: 3e8a8703264a2f4a69428a0aa4dcb512790b2c8c # frozen: v6.0.0
    hooks:
      # Rewriting hooks skip archives and generated output.
      - id: trailing-whitespace
        exclude: ^(courses/|docs/dbt-docs/)
      - id: end-of-file-fixer
        exclude: ^(courses/|docs/dbt-docs/)
      - id: check-yaml
      - id: check-toml
      - id: check-merge-conflict
      # The 1.4 MB JS bundle is generated; everything else stays capped.
      - id: check-added-large-files
        args: [--maxkb=1000]
        exclude: ^docs/dbt-docs/
      # Secret boundary. Deliberately NOT excluded anywhere.
      - id: detect-private-key
```

Tested against the 355 site files. With these excludes, the fixers and the
size check skip the site and `detect-private-key` still scans it and passes.
Without the excludes, `trailing-whitespace` rewrites two generated JS bundles
and `end-of-file-fixer` rewrites `views.sql`.

**Why not a top-level `exclude:`?** A top-level exclude applies to *every*
hook, the secret scanners included. A commit that touches only the site
(exactly what `make market-docs` produces) would then skip
`detect-private-key` and gitleaks entirely. That breaks the guide's own rule:
*a scanner with holes in it is a scanner you cannot cite.*

### Adopted: two dbt hooks, two speeds

Where each kind of dbt check runs, and why:

| Check | pre-commit (commit) | pre-commit (push) | CI | Production |
|---|---|---|---|---|
| `dbt parse` + `dbt lint` | ✅ `dbt-check` | — | ✅ `make dbt-check` | — |
| Unit tests (logic, static inputs) | — | ✅ `dbt-unit-tests` | ✅ inside `dbt build` | ❌ excluded |
| Data tests (the data itself) | — | — | ✅ inside `dbt build` | ✅ every run |

- **Unit tests run at push, not commit.** The standard keeps linters at commit
  and tests at push, so committing stays fast.
- **Data tests are never a hook.** They need a full build on real (here:
  synthetic) data, so they belong to CI and to every production build.
- **Unit tests never run in production.** Their inputs are static; in a prod
  job use `dbt build --exclude-resource-type unit_test`.

```yaml
default_install_hook_types: [pre-commit, commit-msg, pre-push]
# Hooks with no `stages:` run at every installed stage. Default them to commit
# time, or every hook runs again at commit-msg and at push.
default_stages: [pre-commit]

  - repo: local
    hooks:
      - id: dbt-check
        name: dbt parse + lint (market_rehearsal)
        entry: make dbt-check
        language: system
        pass_filenames: false
        files: ^foundations/dbt/market_rehearsal/(.*\.(sql|ya?ml|csv)|\.sqlfluff)$
      - id: dbt-unit-tests
        name: dbt unit tests (market_rehearsal)
        entry: make market-unit
        language: system
        pass_filenames: false
        stages: [pre-push]
        files: ^foundations/dbt/market_rehearsal/(.*\.(sql|ya?ml|csv)|\.sqlfluff)$
```

- **`dbt parse`** catches broken YAML, bad `ref()`s and Jinja errors with no
  warehouse involved. **`dbt lint`** checks SQL against `.sqlfluff`; rules
  without an autofix only warn. Promote one with `flags: warn_error_options:`.
- **`market-unit`** runs `dbt test --select "test_type:unit"` against your
  built dev DuckDB, because unit tests read the tested model's parents (and an
  incremental model's own table) from the warehouse. With no DuckDB file it
  stops and tells you to run `make market`.
- **`default_stages: [pre-commit]` matters.** Without it, adding the pre-push
  shim makes every unstaged hook run again at push, where `ruff-check --fix`
  could rewrite files mid-push (tested with pre-commit 4.7).
- **Re-run `make hooks` after pulling this change.** Without that, the pre-push
  shim isn't installed and the unit-test hook never runs.
- **CI's `lint` job SKIPs both dbt hooks** (`SKIP: dbt-check,dbt-unit-tests`):
  its environment has only the root `dev` group, so it has no dbt. The `dbt`
  job runs the same Make targets, so CI stays a superset of the hooks.

---

## 12. CI with dbt

### What CI already does

The existing `tests` job runs `uv sync --all-packages --all-groups --locked`.
`--all-groups` includes `lj-foundations`'s `dbt` group, so **CI already
installs dbt, and so already depends on `public.cdn.getdbt.com`**. While that
job is green, the runners can reach it. `enable-cache: true` keeps the built
wheel between runs, so a CDN outage only bites when `uv.lock` changes.

### Adopted: a `dbt` job

A separate job, parallel to `tests`, so a dbt failure is reported as a dbt
failure. Full YAML in `.github/workflows/ci.yml`; the steps:

```yaml
    env:
      UV_LOCKED: "1"           # every `uv run` in Make asserts uv.lock is current
      UV_NO_SYNC: "1"          # ...and never re-syncs the root project's packages
    steps:
      # checkout + setup-uv: same SHA pins as the other jobs; Python from .python-version
      - run: uv sync --locked --package lj-foundations   # dbt group comes via `dev`
      - run: make dbt-check    # = the dbt-check hook
      - run: make market       # generate -> load -> bootstrap -> dbt build
```

**Key choices:**

- **`dbt build`** (inside `make market`) runs, in lineage order, each model's
  unit tests, then the model, then its data tests. A failing unit test,
  contract or data test fails the PR.
- **An empty pass, only for a new DuckDB.** dbt runs an incremental model's
  unit tests *before* building it, and those tests read the model's own table.
  In a new DuckDB (every CI run, every fresh clone) that table doesn't exist and
  the test errors. So `make market` checks for the DB file first and, only when
  it's new, runs `make market-bootstrap` (`dbt run --empty`) before the build;
  `fct_market__rvol`'s empty-table guard then turns the real build into a full
  load (verified: identical to `--full-refresh`). An existing dev DB skips the
  pass. Added an incremental model with unit tests to an existing DB? Run
  `make market-bootstrap` once.
- **Only `lj-foundations` is installed,** the member that owns the dbt project,
  with `UV_NO_SYNC` so Make's `uv run` calls don't pull in the root project's
  packages.
- **Baseline static analysis:** `DBT_ENV_STATIC_ANALYSIS` stays unset, because
  `dbt login` is interactive and CI has no session.
- **Same SHA-pinned actions and `persist-credentials: false`** as the existing
  jobs. **No secrets:** DuckDB on synthetic data needs none.
- **Licence:** dbt v2 is free to install and run, CI included; `dbt-oss` stays
  the fallback below only if that ever changes.

### Running strict in CI

`dbt login` is browser-only. Non-interactive runs authenticate with a dbt
platform **service token** in `DBT_CLOUD_ACCOUNT_HOST`, `DBT_CLOUD_ACCOUNT_ID`,
`DBT_CLOUD_TOKEN` and `DBT_CLOUD_PROJECT_ID`. It's unconfirmed whether a free
Developer-plan token unlocks strict. Test it once, read `dbt license info` in
the CI log, and record the result under probe item (g).

### The `dbt-oss` fallback

If the `dbt` licence ever rules out CI use, run the Apache-2.0 build isolated,
**never added to the workspace**:

```bash
uvx --from "dbt-oss>=2.0.11,<2.1" dbt build
```

You lose `dbt lint` and static analysis in that job. Models, tests and
contracts still run.

---

## 13. Makefile targets

The existing targets plus the two proposed ones. Recipe lines start with a real
tab.

```makefile
MARKET_DBT := foundations/dbt/market_rehearsal
DOCS_SITE  := docs/dbt-docs

market-gen:				## Generate bars + events CSVs and the gen_manifest seed
	$(PYTHON) foundations/src/learning_journey/scripts/gen_market_seed.py

market-load:			## Load bars + events into market.duckdb (raw_market schema)
	$(UVRUN) load-market-seed

market-build:			## dbt build from the project folder (the same folder the extension uses)
	cd $(MARKET_DBT) && $(UVRUN) dbt build --profiles-dir .

market-bootstrap:		## Create every model's table/view with zero rows (dbt run --empty)
	cd $(MARKET_DBT) && $(UVRUN) dbt run --empty --profiles-dir .

market: 				## Full pipeline: generate -> load -> [empty pass, new DB only] -> build
	@new_db=0; [ -f "$(MARKET_DB)" ] || new_db=1; \
	$(MAKE) market-gen && $(MAKE) market-load && \
	if [ $$new_db = 1 ]; then $(MAKE) market-bootstrap; fi && \
	$(MAKE) market-build

dbt-check:				## dbt parse + lint for market_rehearsal (pre-commit + CI)
	cd $(MARKET_DBT) && $(UVRUN) dbt parse && $(UVRUN) dbt lint

market-unit:			## dbt unit tests only (pre-push hook); needs a built DB: make market
	cd $(MARKET_DBT) && $(UVRUN) dbt test --select "test_type:unit" --profiles-dir .

market-docs:			## Build the strict docs site into docs/dbt-docs for GitHub Pages
	cd $(MARKET_DBT) && DBT_ENV_STATIC_ANALYSIS=strict \
		$(UVRUN) dbt docs generate --output-dir $(CURDIR)/$(DOCS_SITE)
```

- **`$(CURDIR)/$(DOCS_SITE)`:** an absolute path, so the output lands in the
  repo's `docs/` however deep the project folder sits.
- Add both names to `.PHONY`, and keep the hook's `entry:` and the CI step
  calling the same target names.

---

## 14. Daily command cheat sheet

Run from the project folder unless a `make` target is shown.

| Goal | Command |
|---|---|
| Which dbt am I running? | `uv run dbt --version` · `uv run which dbt` |
| Check the connection | `uv run dbt debug` |
| Validate YAML/Jinja, no warehouse | `uv run dbt parse` |
| Build everything with tests | `uv run dbt build` · `make market` |
| Build one layer and everything downstream | `uv run dbt build --select staging+` |
| Build one folder | `uv run dbt build --select marts.finance` |
| Build one model and everything downstream | `uv run dbt build --select stg_market__bars+` |
| Build one model and everything upstream | `uv run dbt build --select +fct_market__rvol` |
| Run tests only | `uv run dbt test --select <model>` |
| Preview a model's rows | `uv run dbt show --select <model>` |
| Lint / fix / format SQL | `uv run dbt lint` · `uv run dbt lint --fix` · `uv run dbt format` |
| Lint only what changed | `uv run dbt lint --changed` |
| Install / update dbt packages | `uv run dbt deps` · `uv run dbt deps --upgrade` |
| Clean build output | `uv run dbt clean` |
| Signed in? | `uv run dbt login status` |
| One-off baseline run | `DBT_ENV_STATIC_ANALYSIS=baseline uv run dbt build` |
| Column lineage from the CLI | `uv run dbt compile --generate-info-schema` → `uv run dbt show --info column_lineage` |
| Publish the docs site | `make market-docs` |
| Preview the docs site | `uv run dbt docs serve` (port 8580) · `python -m http.server 8000 --directory docs` |
| Upgrade the dbt pin | [`DEPENDENCY_UPDATE_GUIDE.md` §7c](DEPENDENCY_UPDATE_GUIDE.md#7c-raise-the-range-floor-andor-ceiling) |

---

## 15. Troubleshooting — every error we hit

### `CERTIFICATE_VERIFY_FAILED` on `uv add dbt`

The dbt build step downloads the engine with Python's `urllib`, and the
python.org Python 3.14 installer ships without a CA bundle. Run
`Install Certificates.command` once from the Python 3.14 folder in
Applications. Never use `--frozen` or disable verification to get past it
(CORRECTION 66 §6).

### `failed to download https://public.cdn.getdbt.com/…` / `403 Forbidden`

The machine can reach PyPI but not dbt's CDN: a locked-down network, a proxy,
or a Docker build with restricted egress. This happened while writing this
guide. Allow `public.cdn.getdbt.com`, or build where it's reachable and reuse
uv's cache.

### `no prebuilt dbt <version> wheel for this platform`

An Alpine/musl image or an unsupported architecture. Use a glibc base image
(Debian bookworm, `python:3.14-slim`).

### `ParserError: expected ',' or '}', but got '<scalar>'`

```
yaml.parser.ParserError: while parsing a flow mapping
  in "dbt_project.yml", line 3, column 24
expected ',' or '}', but got '<scalar>'
```

An unquoted `{{ env_var(...) }}`. To YAML, `{` opens a flow mapping. Quote the
whole expression:
`+static_analysis: "{{ env_var('DBT_ENV_STATIC_ANALYSIS', 'baseline') }}"`.

### `ScannerError: expected chomping or indentation indicators`

```
yaml.scanner.ScannerError: while scanning a block scalar
expected chomping or indentation indicators, but found '='
```

`require-dbt-version: >=2.0.0,<3.0.0` unquoted: `>` starts a folded block
scalar. Quote it, with no space after `>=`.

### v2 errors on an unused config path

Two causes:

- The key under `models:` (or `seeds:`) doesn't match `name:` in
  `dbt_project.yml`, so the config applies to nothing. Make them identical.
- A folder block such as `intermediate:` is configured before the folder has
  any models. Keep it commented out until the first model exists
  ([§5](#dbt_projectyml)).

### Columns or types missing in the docs site

The site was built in baseline: `.env` wasn't loaded (wrong folder), the
variable is unset, or you're not logged in, so strict fell back. Check
`dbt login status`, then build with `DBT_ENV_STATIC_ANALYSIS=strict` explicitly.

### Column lineage disappeared after `dbt docs generate`

Strict came from a CLI flag on an earlier command, and `docs generate` ran its
own baseline compile over it. Either put strict in the project config (the env
var pattern) or export the existing index with
`dbt docs generate --no-compile`.

### `.env` values ignored

dbt loads `.env` only from the folder you run it in. `cd` into the project
folder, or use the Make target.

### Red Hat YAML marks `static_analysis` as invalid

A false positive from Red Hat's schema, not a dbt problem. Disable the Red Hat
YAML extension for the workspace ([§3](#3-one-time-machine-setup)).

### Lineage tab blank in Cursor

You're in Agent mode. Lineage renders in Editor mode.

### 404 on GitHub Pages after pushing the site

The files were committed correctly, but the **pages build and deployment**
run in the Actions tab was red. Jekyll's template language choked on dbt
Jinja (`{% test … %}`, `{% if is_incremental() %}`) in
`docs/activation_plans/*.md`. A failed build deploys nothing, so new paths
404 while old ones keep serving the last good build. Fix: an empty
`docs/.nojekyll`, committed and pushed.

### Blank page when opening `index.html` directly

The browser blocks the site's data reads on `file://`. Serve it:
`python -m http.server 8000 --directory docs`.

### pre-commit: `docs/dbt-docs/assets/index-….js (1456 KB) exceeds 1000 KB`

Generated output. Add a per-hook `exclude: ^docs/dbt-docs/` on
`check-added-large-files` ([§11](#11-pre-commit-for-a-dbt-project)). Don't use
`SKIP=`, and don't use a top-level exclude.

### pre-commit fixers rewrite files in `docs/dbt-docs/`

`trailing-whitespace` and `end-of-file-fixer` "fix" minified JS and
`views.sql`, which makes the commit fail over and over. Same per-hook exclude.

### `dbt1065` — a package requires a different dbt version

The package's `require-dbt-version` doesn't include 2.0. Upgrade to a release
with the hub's *v2 compatible* badge, or test it yourself before relying on it.

### DuckDB extension (`httpfs`, `parquet`, `spatial`) won't load

The DuckDB driver bundled with dbt v2 can't load extensions. Install the DuckDB
driver with `dbc`, or keep file reading in Python (DataVault's design).

### Type warnings on models using `read_csv()` / `read_parquet()`

Static analysis can't see inside a file at analysis time. Load files into
tables with Python first, then point dbt sources at the tables
(`market_rehearsal` and DataVault both do this).

### `dbt` and `dbt-oss` fighting over the `dbt` command

They were installed into the same environment. Remove `dbt-oss` from it and run
it isolated: `uvx --from dbt-oss dbt …`.

### Strict mode quietly stopped working after a break

The login expires after 7 days without using dbt. Run `uv run dbt login` again.

---

## 16. Production rules

1. **One dbt per project, pinned in `uv.lock`.** No global installs, and the
   extension points at `.venv/bin/dbt`.
2. **Run dbt from the project folder, through one Make spelling.** `.env`,
   profile lookup and uv's member selection all depend on it.
3. **`profiles.yml` in the project root only while it holds no credentials.**
   The day it needs one, the profile moves to `~/.dbt/` and the secret goes
   through `env_var()`. Never a literal secret in a committed file.
4. **Quote every Jinja expression in YAML, and quote `require-dbt-version`.**
5. **Strict in development, baseline in deployment, switched by one env var.**
   CI gets strict only once it can authenticate.
6. **`dbt build`, never `dbt run`, wherever it matters.** Tests and contracts
   gate every model.
7. **Commit `package-lock.yml` with `packages.yml`, and only add
   v2-compatible packages.**
8. **Tool config lives in files** (`.sqlfluff`, `dbt_project.yml`), never in
   hook or CI `args:`.
9. **Generated output is excluded per hook from fixers and size checks, never
   from secret scanners.**
10. **Publish docs only from synthetic data.** The site ships your SQL, run
    history and git SHAs.
11. **Folders are the structure.** Staging is grouped by source system,
    intermediate and marts by business area, and folders carry the
    materialization and schema defaults. Only staging calls `source()`. Tags
    are for exceptions, and every deviation from dbt's guide is written down
    in `dbt/README.md`.

---

## 17. Sources

- Install and distributions — [Install dbt](https://docs.getdbt.com/docs/local/install-dbt.md) ·
  [Install dbt OSS](https://docs.getdbt.com/docs/local/install-dbt-v2.md) ·
  [Comparing dbt and dbt OSS](https://docs.getdbt.com/blog/comparing-dbt-and-dbt-oss)
- Package build backend — the `dbt-2.0.12` source package on PyPI
  (`_dbt_sa_build/__init__.py`, `assets.json`), read 20 Nov 2026
- Profiles and environment — [About profiles.yml](https://docs.getdbt.com/docs/local/profiles.yml.md) ·
  [Configure environment variables](https://docs.getdbt.com/docs/local/configure-environment-variables.md)
- DuckDB — [Connect DuckDB to dbt v2](https://docs.getdbt.com/docs/local/connect-data-platform/duckdb-setup?version=2) ·
  [DuckDB now ships inside dbt v2 (duckdb.org)](https://duckdb.org/2026/09/22/dbt-fusion)
- Static analysis — [About static analysis](https://docs.getdbt.com/docs/build/about-static-analysis?version=2) ·
  [`static_analysis` config](https://docs.getdbt.com/reference/resource-configs/static-analysis.md) ·
  [Optimize static analysis for development and deployment](https://docs.getdbt.com/best-practices/optimize-static-analysis-for-development-and-deployment)
- Login — [About dbt login](https://docs.getdbt.com/reference/commands/login.md) ·
  [dbt login (v2.0), non-interactive auth](https://docs.getdbt.com/reference/commands/login?version=2.0)
- Project structure — [How we structure our dbt projects](https://docs.getdbt.com/best-practices/how-we-structure/1-guide-overview) ·
  [Staging](https://docs.getdbt.com/best-practices/how-we-structure/2-staging) ·
  [Intermediate](https://docs.getdbt.com/best-practices/how-we-structure/3-intermediate) ·
  [Marts](https://docs.getdbt.com/best-practices/how-we-structure/4-marts) ·
  [The rest of the project](https://docs.getdbt.com/best-practices/how-we-structure/5-the-rest-of-the-project) ·
  [Mapping folders to warehouse schemas](https://docs.getdbt.com/best-practices/how-we-structure/6-mapping-folders-to-warehouse) ·
  [`test-paths`](https://docs.getdbt.com/reference/project-configs/test-paths.md) ·
  [dbt-project-evaluator: structure rules](https://dbt-labs.github.io/dbt-project-evaluator/0.8/rules/structure/)
- Docs v2 — [About dbt docs commands (v2)](https://docs.getdbt.com/reference/commands/cmd-docs?version=2) ·
  [Column-level lineage](https://docs.getdbt.com/docs/explore/column-level-lineage) ·
  [dbt Information Schema](https://docs.getdbt.com/docs/build/dbt-information-schema?version=2.0)
- Lint — [About dbt lint](https://docs.getdbt.com/reference/commands/lint?version=2)
- Packages — [About dbt deps](https://docs.getdbt.com/reference/commands/deps) ·
  [`require-dbt-version`](https://docs.getdbt.com/reference/project-configs/require-dbt-version.md) ·
  [Supported features (package compatibility)](https://docs.getdbt.com/docs/dbt/supported-features) ·
  [dbt_utils on the package hub](https://hub.getdbt.com/dbt-labs/dbt_utils/latest/)
- Extension — [About the dbt extension](https://docs.getdbt.com/docs/about-dbt-extension.md) ·
  [Configure your local environment](https://docs.getdbt.com/docs/configure-dbt-extension.md) ·
  [Version compatibility](https://docs.getdbt.com/docs/dbt-versions/dbt-version-compatibility.md)
