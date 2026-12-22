{{
    config(
        materialized='ephemeral'
    )
}}

with orders as (
    select * from {{ ref('int_jaffle_shop__orders') }}
),

order_sequences as (
    select
        orders.*,
        row_number() over (order by orders.order_id) as transaction_seq,
        row_number() over (
            partition by orders.customer_id
            order by orders.order_id
        ) as customer_sales_seq
    from orders
    order by 1
),

final as (
    select
        order_id,
        customer_id,
        order_placed_at,
        order_status,
        payment_finalized_date,
        customer_lifetime_value,
        transaction_seq,
        customer_sales_seq,
        coalesce(total_amount_paid, 0) as total_amount_paid
    from order_sequences
)

select * from final
order by 3 desc
