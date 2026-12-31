with orders as (
    select * from {{ ref('int_jaffle_shop__orders') }}
),

agg as (
    select
        location_id,
        customer_id,
        location_name,
        customer_name,
        round(sum(order_total), 2) as total_revenue,
        round(sum(tax_paid), 2) as total_tax_paid
    from orders
    group by 1, 2, 3, 4
    order by 5 desc
),

tax_rates as (
    select
        agg.*,
        round(agg.total_tax_paid / agg.total_revenue, 2) as tax_rate
    from agg

)

select * from tax_rates
