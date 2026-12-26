with orders as (
    select * from {{ ref('core_platform', 'fct_finance__orders') }}
),

agg as (
    select
        ordered_at,
        round(sum(order_total), 2) as order_revenue
    from orders
    group by 1
)

select * from agg
