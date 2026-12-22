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

acum_total as (
    select
        orders.*,
        order_payments.payment_finalized_date,
        order_payments.total_amount_paid,
        sum(order_payments.total_amount_paid) over (
            partition by orders.customer_id
            order by orders.order_placed_at
        ) as customer_lifetime_value
    from orders
    left join order_payments
        on orders.order_id = order_payments.order_id
    order by 1
)

select * from acum_total
