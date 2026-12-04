---
paths:
  - "**/*.sql"
  - "**/dbt_project.yml"
  - "**/models/**/*.yml"
  - "**/models/**/*.yaml"
  - "**/macros/**"
  - "**/snapshots/**"
  - "**/seeds/**/*.yml"
  - "**/profiles.yml"
---

<!-- GENERATED FILE — DO NOT EDIT.
     Body:    .github/docs/prompts/rules/dbt-sql.md
     Scoping: the `globs:` field in that file
     Rebuild: make claude-rules

     `.claude/rules/` does not expand @path imports (ADR-0009), so this file
     carries a full copy of the rule body rather than a pointer to it.
-->

# dbt & SQL Standards (Analytics Engineering)

> ✅ **Accepted and deployed (December 2026).** Added in the November 2026 review to close a
> gap: Analytics Engineer is the first door (CORRECTION 54) and DataVault's dbt slice is the
> soft job-search trigger, yet nothing in the rule set governed SQL or dbt. The conventions
> below are the ones `learning_journey/foundations/dbt/market_rehearsal` already uses,
> written down so every project inherits them.
>
> Python-side data rules live in `python-core.md`. Pipeline tests in `testing-and-eval.md`.

---

## 🧪 Engine of record (CORRECTION 66)

- **dbt v2 with built-in DuckDB** — the `dbt` distribution, pinned `dbt==2.0.*` in `uv.lock`
  — is the engine of record **once the compatibility probe passes**. Until it does, **dbt
  Core 1.12 + dbt-duckdb** is the fallback. Both stay pinned through uv. Never install a
  global `dbt`.
- The official extension (`dbtLabsInc.dbt`) points its dbt path at the uv-pinned
  `.venv/bin/dbt`. Only one dbt extension at a time.
- Known v2 DuckDB gaps (dbt#14393): Python-model parity, external materialization,
  plugins, some seed configs, and no DuckDB extensions (httpfs, parquet, spatial) in the
  bundled driver. Models that read files with `read_csv()` / `read_parquet()` can raise type
  warnings, so **staging reads tables Python has already loaded** (CORRECTION 56 split).
- The `dbt` PyPI package downloads a platform binary during the build. CI and Docker
  syncs need outbound HTTPS to that CDN.

## 🗂️ Layers and naming

| Layer | Folder | Name | Materialization | Rule |
|---|---|---|---|---|
| Sources | `models/staging/<source>/_<source>__sources.yml` | `source('<source>', '<table>')` | — | Declared once, with `loaded_at_field` + freshness |
| Staging | `models/staging/<source>/` | `stg_<source>__<entity>` | view | 1 : 1 with a source table; rename, cast, nothing else |
| Intermediate | `models/intermediate/<domain>/` | `int_<domain>__<verb>` | view / ephemeral | Joins and business logic that marts share |
| Marts | `models/marts/<domain>/` | `fct_<domain>__<entity>` · `dim_<entity>` | table / incremental | **Contract enforced**, grain documented and tested |

- Double underscore separates the source/domain from the entity — `stg_market__bars`,
  `fct_market__rvol`, PostCheck's `fct_document_reviews`.
- One YAML per folder (`_<source>__models.yml`). Every model and every column has a
  `description`.
- Custom schemas go through the project's `generate_schema_name` macro:
  `<target>_<custom>` in dev/CI, plain `<custom>` in prod. The macro fails at compile time
  on an empty schema.

## 📐 SQL style

```sql
-- ✅ Import CTEs first: every ref()/source() is pulled in by a top-level CTE.
--    (This is dbt v2's DBT01 `import_ctes` lint rule; it makes lineage readable.)
with bars as (
    select * from {{ ref('stg_market__bars') }}      -- select * only in an import CTE
),

daily_volume as (
    select
        ticker,
        session_date,
        volume
    from bars
)

select                                                -- marts list every column explicitly
    ticker,
    session_date,
    volume
from daily_volume
```

- Lowercase keywords, trailing commas, one column per line, CTE names that say what they hold.
- **No `order by` in a model.** A table has no order. Sorting belongs to the query that
  reads it, and in a mart it only costs time.
- **No `select *` in a mart's final select.** An upstream column that appears unannounced
  is how a mart changes shape without a code review.
- **Money is integer cents** in every layer (the same rule as the Python side). Convert to
  dollars only at the presentation edge, in one macro (`cents_to_dollars`). Prices that
  need decimals use one type everywhere (`to_price` → `decimal(18, 4)`), never `float` or
  `double`.
- Timestamps are timezone-explicit, and point-in-time joins say which side of the boundary
  wins (DuckDB `asof left join … on a.ts < b.ts`, with a comment on why `left`).

## ✅ Contracts and tests — what each one catches

| Mechanism | Catches | Where |
|---|---|---|
| **Contract** (`contract: {enforced: true}` + `data_type` per column) | A model that changed shape | every mart, and staging that feeds Python |
| **Constraints** (`not_null`, `primary_key`) | Bad rows, where the adapter enforces them | marts |
| **Data tests** (`unique`, `not_null`, `relationships`, `accepted_values`) | Bad data in built tables | every model; the grain gets a `unique` test |
| **Unit tests** (`unit_tests:` with given / expect) | Wrong *logic*, on fixed inputs | every non-trivial transformation |
| **Singular tests** (`tests/assert_*.sql`) | Domain invariants — totals reconcile, no look-ahead | reconciliation, PIT models |
| **Source freshness** | A feed that stopped arriving | every source with a `loaded_at_field` |

```yaml
models:
  - name: fct_market__event_entries
    description: One row per insider event, with the first session open after acceptance.
    config:
      contract: {enforced: true}
    columns:
      - name: event_id
        data_type: varchar
        data_tests: [not_null, unique]          # the grain, tested
    data_tests:
      - dbt_utils.expression_is_true:           # only if dbt_utils is installed
          arguments:
            expression: "entry_session is null or session_open_at > accepted_at"
```

- New generic-test syntax: test inputs go under `arguments:` (as in `market_rehearsal`).
- **State the grain** in the description ("one row per (packet, review run)") and test it.
  An untested grain gets violated sooner or later.
- Reconciliation models assert that totals tie out, and **quarantine** unmatched rows into
  their own model. A silent `inner join` that drops rows is the defect to rule out.

## 🔁 Incremental models — idempotency is the contract

- Every incremental model has a `unique_key` and is **safe to re-run** for the same window
  — the same idempotency rule as retried writes (`observability.md`).
- Prefer `incremental_strategy: microbatch` for time-series facts (batched by
  `event_time`, retriable per batch). Otherwise use `merge` with the key.
- A `--full-refresh` must give the same result as the incremental history. Prove it
  once, in CI or the probe.
- Snapshots are declared in YAML (`snapshots:`), with `unique_key` and a `check` or
  `timestamp` strategy.

## 🚀 Commands, CI and hooks

```bash
uv run dbt build                                   # run + test, in DAG order
uv run dbt build --empty                           # schema-only: contracts + SQL compile, no data
uv run dbt build --select state:modified+ --defer --state prod-artifacts/   # slim CI
uv run dbt source freshness
uv run dbt docs generate                           # static site → GitHub Pages
```

- **CI runs `dbt build`** (tests included) on every PR against a CI schema, and it is
  merge-blocking like the eval gate. Slim CI (`state:modified+` + `--defer`) once prod
  artifacts exist.
- **Lint:** `dbt lint` (v2) replaces SQLFluff, which is not natively v2-compatible. Wire it
  as a local pre-commit hook only after probe item (e) passes, and keep the hook a strict
  subset of CI (CORRECTION 21).
- Check the `dbt` licence for GitHub Actions use (probe item g). `dbt-oss` (Apache 2.0) is
  the CI fallback.

## 🔒 Data & profiles

- **`profiles.yml` is committed only when it holds no credentials** (a local DuckDB path).
  Anything else reads `{{ env_var('...') }}`. A password in a profile is a gitleaks finding.
- `*.duckdb`, `target/`, `dbt_packages/` and `logs/` are gitignored. Seeds are **synthetic
  only**, and a seed that came from production data is a disclosure.
- Generated docs (`docs/dbt-docs/`) are committed only from synthetic builds. They embed
  sample values.

## ✅ dbt Checklist (before commit)

- [ ] Engine and version from `uv.lock`; no global dbt
- [ ] Layer + name follow the table above; YAML descriptions on every model and column
- [ ] Every mart: contract enforced, grain stated **and** tested
- [ ] Non-trivial logic has a unit test; reconciliations have a tie-out test
- [ ] No `order by` in models; no `select *` in a mart's final select; money in cents
- [ ] Incremental models have `unique_key` and re-run cleanly
- [ ] `uv run dbt build` passes locally; sources have freshness
- [ ] No credentials in `profiles.yml`; seeds synthetic
