with ordered as (
    select
        security_id,
        ticker,
        security_name,
        listing_status,
        valid_from,
        valid_to,
        known_from,
        is_deleted,
        is_current,
        row_number() over w as version_number,
        coalesce(lag(ticker) over w, 'N/A(original)') as previous_ticker
    from {{ ref('dim_market__securities') }}
    window w as (partition by security_id order by valid_from)
    order by security_id, valid_from, security_version_id
)

select
    security_id,
    version_number,
    previous_ticker,
    ticker,
    security_name,
    listing_status,
    valid_from,
    valid_to,
    known_from,
    is_deleted,
    is_current
from ordered

-- Take order by ticker desc out of the model and sort when you read.
-- dbt's own docs describe ORDER BY as mainly a tool for exploring
-- data and ad hoc queries against marts.
