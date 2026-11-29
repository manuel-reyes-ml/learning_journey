-- 1) Open for inspection (read-only)
ATTACH 'FOUNDATIONS/DBT/MARKET_REHEARSAL/MARKET.DUCKDB' AS REHEARSAL (READ_ONLY);

-- 2) Look around
-- SUMMARIZE rehearsal.main.your_model;
SELECT * FROM rehearsal.main.your_model LIMIT 20;

-- 3) Release the lock before dbt build
DETACH REHEARSAL


-- Run one statement at a time through the extension; Cmd+Shift+P → type “DuckDB” shows
-- its run-query commands. If the relative path doesn’t resolve, use the full
-- /Users/manuelreyes/... path from your error message.
