-- 1) Open for inspection (read-only)
attach 'foundations/dbt/market_rehearsal/market.duckdb' as rehearsal (read_only);

-- 2) Look around
-- SUMMARIZE rehearsal.main.your_model;
select * from rehearsal.main.your_model limit 20;

-- 3) Release the lock before dbt build
detach rehearsal


-- Run one statement at a time through the extension; Cmd+Shift+P → type “DuckDB” shows
-- its run-query commands. If the relative path doesn’t resolve, use the full
-- /Users/manuelreyes/... path from your error message.
