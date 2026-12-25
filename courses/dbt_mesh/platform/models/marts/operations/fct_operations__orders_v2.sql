with orders as (
    select * from {{ ref('int_jaffle_shop__orders') }}
),

final as (
    select
        order_id,
        location_id,
        customer_id,
        order_total as order_amount,
        tax_paid,
        ordered_at,
        customer_name,
        location_name,
        tax_rate,
        location_opened_at::date as location_opened_at,
        -- date_part() works in DuckDB, but it's stricter than Snowflake. Snowflake accepts
        -- both 'month' and plain month, while DuckDB needs the part name as a string.
        -- Without quotes, DuckDB looks for a column with that name.
        date_part('month', ordered_at::date) as ordered_month,
        date_part('day', ordered_at::date) as ordered_day,
        date_part('year', ordered_at::date) as ordered_year
    from orders
)

select * from final
