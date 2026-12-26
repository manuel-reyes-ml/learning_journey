with orders as (
    select * from {{ ref('core_platform', 'fct_finance__orders') }}
),

agg as (
    select
        location_name,
        tax_rate,
        round(sum(tax_paid), 2) as total_tax_paid,
        count(order_id) as order_count
    from orders
    group by 1, 2
)

select * from agg
