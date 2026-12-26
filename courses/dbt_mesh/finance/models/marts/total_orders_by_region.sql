with orders as (
    select * from {{ ref('core_platform', 'fct_finance__orders') }}
),

agg as (
    select
        ordered_at,
        location_name,
        count(order_id) as order_count,
        round(sum(order_total), 2) as orders_revenue
    from orders
    group by 1, 2
)

select * from agg
