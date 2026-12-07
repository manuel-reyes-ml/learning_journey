-- Where the rows go: a schema named after yours with _dbt_test__audit added,
-- holding one table per test, named after the test ->
-- dbt_mreyes_dbt_test__audit.assert_no_lookahead
{{ config(store_failures = true) }}

-- returns any entry whose session opened at or before
-- its filed_at 📈 accepted_at. Zero rows = pass.
select
    e.event_id,
    e.accepted_at,
    e.entry_session,
    e.session_open_at
from {{ ref('fct_market__event_entries') }} as e
where e.session_open_at <= e.accepted_at

-- When a test fails, dbt prints a “See test failures:” line with the select to run, for example:
-- 'select * from dbt_mreyes_dbt_test__audit.assert_no_lookahead;'
