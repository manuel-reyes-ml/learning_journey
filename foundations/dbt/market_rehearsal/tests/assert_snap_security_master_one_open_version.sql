-- Every security has exactly ONE open version (dbt_valid_to = the "still open"
-- value), whether that version is live or a deleted marker. Zero would mean a
-- security fell out of history; two would mean overlapping truths.
select
    s.security_id,
    count(*) as n_open
from {{ ref('snap_market__security_master') }} as s
where s.dbt_valid_to = {{ var('snapshot_valid_to_current') }}
group by s.security_id
having count(*) <> 1
