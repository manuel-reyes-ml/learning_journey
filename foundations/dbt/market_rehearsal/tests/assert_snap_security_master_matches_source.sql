-- Reconciliation: the snapshot's current versions must equal today's source,
-- column for column, in both directions.
-- Why: the timestamp strategy trusts updated_at. If the vendor changes a value
-- but forgets to move updated_at, the snapshot never notices; this test does.
-- EXCEPT is a set difference and treats NULL = NULL, unlike `=` in a join.
with live as (
    select
        security_id,
        ticker,
        security_name,
        sector,
        exchange,
        listing_status
    from {{ source('market', 'security_master') }}
),

current_versions as (
    select
        security_id,
        ticker,
        security_name,
        sector,
        exchange,
        listing_status
    from {{ ref('snap_market__security_master') }}
    where
        dbt_valid_to = {{ var('snapshot_valid_to_current') }}
        and not cast(dbt_is_deleted as boolean)
),

source_only as (
    select * from live
    except
    select * from current_versions
),

snapshot_only as (
    select * from current_versions
    except
    select * from live
)

select
    'in source, not current in snapshot' as problem,
    *
from source_only
union all
select
    'current in snapshot, not in source' as problem,
    *
from snapshot_only
