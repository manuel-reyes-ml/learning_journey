-- Reconciliation: the snapshot's current versions must equal today's source,
-- column for column, in both directions.
-- Why: the timestamp strategy trusts updated_at. If the vendor changes a value
-- but forgets to move updated_at, the snapshot never notices; this test does.
-- EXCEPT is a set difference and treats NULL = NULL, unlike `=` in a join.
-- EXCEPT means "give me the rows in the first query that are not in the second."
-- It compares whole rows: every column has to match for two rows to count as the same.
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

-- New or changed records the snapshot hasn't picked up yet
source_only as (
    select * from live
    except
    select * from current_versions
),

-- Records that were deleted or changed in the source, so the snapshot is out of date
snapshot_only as (
    select * from current_versions
    except
    select * from live
)

-- Together they give you a full two-way diff. If both come back empty, the two tables
-- match exactly. A changed record shows up in both CTEs: its new version in source_only
-- and its old version in snapshot_only.
select
    *,
    'in source, not current in snapshot' as problem
from source_only
union all
select
    *,
    'current in snapshot, not in source' as problem
from snapshot_only


-- Small example:

-- live:               current_versions:
-- (1, 'Ana',  100)    (1, 'Ana',  100)
-- (2, 'Luis', 250)    (2, 'Luis', 200)   ← amount differs
-- (3, 'Rosa', 75)                        ← missing from snapshot

-- source_only   → (2,'Luis',250), (3,'Rosa',75)
-- snapshot_only → (2,'Luis',200)

-- Four things to know:
-- Order matters. Unlike UNION or INTERSECT, EXCEPT is not commutative. A EXCEPT B and B EXCEPT A
--  give different results, which is why you need both CTEs.
-- Columns are matched by position, not by name. Both sides need the same number of columns, and
--  their types have to be compatible position by position. That makes select * risky. If current_versions
--  still has snapshot metadata columns (like dbt_valid_from), or the columns are in a different order,
--  you'll get an error or a wrong diff. Listing the business columns explicitly on both sides is safer.
-- NULLs count as equal. For this operation, all NULL values are treated as the same. That's a big advantage
--  over a JOIN ... WHERE a.col <> b.col comparison, where NULL <> NULL quietly drops rows.
-- Duplicates are removed. If you don't specify DISTINCT or ALL, the default is DISTINCT. Use EXCEPT ALL
--  if you need duplicate counts to match too. Support varies by engine. In Oracle the keyword is MINUS,
--  and BigQuery needs you to write EXCEPT DISTINCT explicitly.
