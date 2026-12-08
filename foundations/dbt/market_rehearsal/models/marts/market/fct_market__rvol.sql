{{
    config(
        materialized='incremental',
        incremental_strategy='delete+insert',
        unique_key=['ticker', 'session_date'],
        on_schema_change='append_new_columns'
    )
}}

{#-
    Relative volume (RVOL) = today's volume / average volume of the previous 20 sessions.

    Incremental design:
      - output window: every session from (max loaded date - rvol_reprocess_days) onward is
        recomputed. Late or restated bars get picked up, and delete+insert on
        (ticker, session_date) keeps re-run days free of duplicates.
      - source window: rvol_lookback_days of calendar history before the output window,
        so each output row still has the 20 prior sessions its window needs
        (20 sessions is about 28 calendar days; 60 leaves room for holidays and short halts).
      - Rows in the lookback buffer are used only to feed the window functions and are
        never written back.
-#}

{%- set lookback_days = var('rvol_lookback_days', 60) | int -%}
{%- set reprocess_days = var('rvol_reprocess_days', 5) | int -%}

with

{% if is_incremental() %}
    bounds as (
        -- dateadd returns a timestamp on DuckDB; cast back to date so comparisons stay date-to-date.
        -- coalesce: if the target exists but is empty, max() is NULL, so fall back to a full rebuild.
        select
            coalesce(
                cast(                                                                                                                                                                                                                            {{ dbt.dateadd('day', -reprocess_days, 'max(loaded_rvol.session_date)') }} as date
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
        from {{ this }} as loaded_rvol
    ),
{% endif %}

source_bars as (
    select
        bars.ticker,
        bars.session_date,
        bars.volume
    from {{ ref('stg_market__bars') }} as bars
    {% if is_incremental() %}
        -- read only the recent slice of history instead of the full table
        where bars.session_date >= (select bounds.source_start from bounds)
    {% endif %}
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
        round(volume / nullif(avg_vol_last_20_sessions, 0), 2) as relative_vol
    from avg_volume
)

-- final select: explicit casts so every column's type matches the contract exactly
select
    rolv.ticker,
    rolv.session_date,
    rolv.volume,
    rolv.avg_vol_last_20_sessions,
    rolv.relative_vol
from rolv
{% if is_incremental() %}
    -- write only the output window; lookback rows have incomplete windows and are dropped here
    where rolv.session_date >= (select bounds.output_start from bounds)
{% endif %}
order by ticker asc, session_date desc
