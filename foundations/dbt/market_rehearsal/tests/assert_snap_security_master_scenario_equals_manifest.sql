-- Runs ONLY in `make market-snapshot-scenario` (vendor day 1 -> 2 -> 2), which
-- passes --vars '{snapshot_scenario: true}'. In a normal build the snapshot has
-- seen one delivery, so these totals can't hold; disabled = not even parsed in.
{{ config(enabled = var('snapshot_scenario', false)) }}

with snap as (
    select * from {{ ref('snap_market__security_master') }}
),

actual as (
    select
        count(*) as snap_rows,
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
