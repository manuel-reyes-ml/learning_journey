with orders as (
    select * from {{ ref('int_jaffle_shop__orders') }}
),

agg as (
    select
        location_id,
        customer_id,
        location_name,
        customer_name,
        round(sum(order_total), 2) as total_revenue
    from orders
    group by 1, 2, 3, 4
    order by 5 desc
)

select * from agg
