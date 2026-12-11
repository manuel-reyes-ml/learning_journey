-- Runs ONLY in `make market-snapshot-scenario` (vendor day 1 -> 2 -> 2), which
-- passes --vars '{snapshot_scenario: true}'. In a normal build the snapshot has
-- seen one delivery, so these totals can't hold; disabled = not even parsed in.
{{ config(enabled = var('snapshot_scenario', false)) }}

with snap as (
    select * from {{ ref('snap_market__security_master') }}
),

-- FILTER attaches a WHERE condition to one aggregate only. Your line counts the rows
-- where dbt_is_deleted is true, and the rest of the query still sees every row.
-- The difference from a normal WHERE is scope. A WHERE on the whole query removes rows
-- before any aggregation, so it affects every aggregate in the SELECT list.
-- FILTER (WHERE ...) applies to a single aggregate, so different aggregates
-- in one query can each work on a different subset of rows.
actual as (
    select
        count(*) as snap_rows,
        -- dbt adds dbt_is_deleted when the snapshot is set to hard_deletes='new_record',
        -- and dbt stores it as a string value indicating if the record has been deleted
        -- (True if deleted, False if not deleted). FILTER needs a real boolean, so the
        -- string 'True' / 'False' gets cast first.
        count(*) filter (where cast(dbt_is_deleted as boolean)) as snap_deleted
    from snap
),

checks as (
    -- One row per check, with a readable name; the test returns the failed ones.
    select
        'row count = manifest (the repeated day 2 must add nothing)' as check_name,
        a.snap_rows = m.expected_snap_rows as passed
    from actual as a
    cross join {{ ref('gen_manifest') }} as m
    union all
    select
        'deleted_markers = manifest' as check_name,
        a.snap_deleted = m.expected_snap_deleted as passed
    from actual as a
    cross join {{ ref('gen_manifest') }} as m
    union all
    -- A delisting the vendor REPORTED starts on the vendor's clock, not yours.
    select
        'DLTA delisted version starts at the vendor time 2026-04-20 16:00' as check_name,
        count(*) = 1 as passed
    from snap
    where
        security_id = '0000000404-A'
        and listing_status = 'delisted'
        and dbt_valid_from = cast('2026-04-20 16:00:00' as timestamp)
)

select check_name
from checks
where not passed


-- Two small things to know on FILTER:
-- NULLs drop out. If an older snapshot row has a NULL dbt_is_deleted, it isn't counted
--  as deleted. That's usually what you want.
-- It works with any aggregate, not just count. For example,
--  sum(amount) filter (where status = 'paid'). With a window function, the order is:
--  aggregate function, then filter clause, then over clause.
