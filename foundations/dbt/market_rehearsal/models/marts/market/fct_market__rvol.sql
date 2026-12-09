-- incremental keeps the table between runs. delete+insert with unique_key replaces rows
-- that have the same key. on_schema_change is required because the contract is enforced.
-- 'delete+insert' dbt deletes the rows in the table that have the same (ticker, session_date)
-- as the new results, then inserts the new results. Reruns and corrected bars replace rows
-- instead of duplicating them.
{{
    config(
        materialized='incremental',
        incremental_strategy='delete+insert',
        unique_key=['ticker', 'session_date'],
        on_schema_change='append_new_columns'
    )
}}

{#-
    fct_market__rvol
    Grain: one row per ticker per trading session.
    Relative volume (RVOL) = session volume / average volume of the previous 20 sessions.
    RVOL is NULL until a ticker has 20 prior sessions.

    Incremental design:
      - output window: every session from (max loaded date - rvol_reprocess_days) onward is
        recomputed, so late or restated bars are picked up; delete+insert on
        (ticker, session_date) replaces those rows instead of duplicating them.
      - source window: rvol_lookback_days of calendar history before the output window,
        so each recomputed row still sees its 20 prior sessions
        (20 sessions is about 28 calendar days; 60 leaves room for holidays and short halts).
      - lookback rows only feed the window functions; they are never written back.
-#}

-- Reads a project variable, with a default if it isn't set. Override it with --vars or

{%- set lookback_days = var('rvol_lookback_days', 60) | int -%}
{%- set reprocess_days = var('rvol_reprocess_days', 5) | int -%}

-- bounds always exists, so the SQL has the same shape on every run;
-- only its contents change between a full build and an incremental run
with bounds as (
    -- True only when the table already exists, the model is incremental, and you didn't pass
    -- --full-refresh. Everything inside it disappears on the first run or a full refresh.
    -- On a full refresh, every is_incremental() block disappears, so the same SQL runs over the whole history.
    {% if is_incremental() %}
        -- dateadd returns a timestamp on DuckDB; cast back to date so comparisons stay date-to-date.
        -- coalesce: if the target exists but is empty, max() is NULL, so fall back to a full rebuild.
        select
            coalesce(
                cast(
                    -- A built-in dbt macro that writes the correct date arithmetic for whichever database you use.
                    {{ dbt.dateadd('day', -reprocess_days, 'max(loaded_rvol.session_date)') }} as date
                ),
                cast('1900-01-01' as date)
            ) as output_start,
            coalesce(
                cast(
                        {{
                            dbt.dateadd('day', -(reprocess_days + lookback_days), 'max(loaded_rvol.session_date)')
                        }} as date
                ),
                cast('1900-01-01' as date)
            ) as source_start
        -- 'this' model's own table in the warehouse. It's used to find the last date already loaded.
        from {{ this }} as loaded_rvol
    {% else %}
        -- first build or --full-refresh: no lower bound, so read and write the full history
        select
            cast('1900-01-01' as date) as output_start,
            cast('1900-01-01' as date) as source_start
    {% endif %}
),

source_bars as (
    select
        bars.ticker,
        bars.session_date,
        bars.volume
    from {{ ref('stg_market__bars') }} as bars
    -- incremental: read only the recent slice of history instead of the full table
    where bars.session_date >= (select bounds.source_start from bounds)
),

acc_volume as (
    select
        ticker,
        session_date,
        volume,
        count(*) over prev_20 as n_prev_sessions,
        case
            when count(*) over prev_20 = 20
                then cast(sum(volume) over prev_20 as bigint)
        end as vol_last_20_sessions  -- NULL until a full 20-session history exists
    from source_bars
    window prev_20 as (
        partition by ticker
        order by session_date
        rows between 20 preceding and 1 preceding
    )
),

avg_volume as (
    select
        ticker,
        session_date,
        volume,
        vol_last_20_sessions,
        n_prev_sessions,
        -- kept as a decimal (no bigint cast) so relative_vol stays precise;
        -- dividing by 20.0 is safe because vol_last_20_sessions is non-NULL only when n_prev_sessions = 20
        vol_last_20_sessions / n_prev_sessions as avg_vol_last_20_sessions
    from acc_volume
),

rolv as (
    select
        ticker,
        session_date,
        volume,
        vol_last_20_sessions,
        n_prev_sessions,
        avg_vol_last_20_sessions,
        -- nullif preventing division by zero.
        round(volume / nullif(avg_vol_last_20_sessions, 0), 2) as relative_vol
    from avg_volume
)

-- final select: explicit casts so every column's type matches the contract exactly
select
    cast(rolv.ticker as varchar) as ticker,
    cast(rolv.session_date as date) as session_date,
    cast(rolv.volume as bigint) as volume,
    cast(rolv.avg_vol_last_20_sessions as double) as avg_vol_last_20_sessions,
    cast(rolv.relative_vol as double) as relative_vol
from rolv
-- incremental: write only the output window; lookback rows have incomplete windows and are dropped here.
where rolv.session_date >= (select bounds.output_start from bounds)
order by ticker asc, session_date desc
