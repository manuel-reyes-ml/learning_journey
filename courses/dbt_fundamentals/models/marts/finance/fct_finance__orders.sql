{{
    config(
        materialized='ephemeral'
    )
}}

with orders as (
    select * from {{ ref('stg_jaffle_shop__orders') }}
),

payments as (
    select * from {{ ref('stg_stripe__payments') }}
),

order_payments as (
    select
        order_id,
        max(created_at) as payment_finalized_date,
        sum(payment_amount) as total_amount_paid
    from payments
    where payment_status <> 'fail'
    group by 1
),

final as (
    select
        orders.order_id,
        orders.customer_id,
        orders.order_placed_at,
        orders.order_status,
        order_payments.payment_finalized_date,
        coalesce(order_payments.total_amount_paid, 0) as total_amount_paid
    from orders
    left join order_payments
        on orders.order_id = order_payments.order_id
)

select * from final
order by 3 desc
