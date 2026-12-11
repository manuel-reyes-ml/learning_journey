-- Versions of one security must line up end to start, never overlap.
-- Two half-open ranges [from, to) overlap when each starts before the other ends.
-- Also returns any version that ends before (or when) it starts.
select
    a.security_id,
    a.dbt_scd_id,
    a.dbt_valid_from,
    a.dbt_valid_to,
    b.dbt_scd_id as overlaps_with
from {{ ref('snap_market__security_master') }} as a
left join {{ ref('snap_market__security_master') }} as b
    on
        a.security_id = b.security_id
        and a.dbt_scd_id <> b.dbt_scd_id
        and a.dbt_valid_from < b.dbt_valid_to
        and a.dbt_valid_to > b.dbt_valid_from -- was: b.dbt_valid_from < a.dbt_valid_to
where
    b.dbt_scd_id is not null
    or a.dbt_valid_to <= a.dbt_valid_from
