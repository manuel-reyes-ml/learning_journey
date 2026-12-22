-- Reuse outside dbt: DuckDB saves the function in the database file,
-- so a notebook can call dbt_mreyes.payment_method_group('coupon').

with payments as (
    select * from {{ ref('stg_stripe__payments') }}
),

grouped as (
    select
        payment_id,
        order_id,
        payment_method,
        payment_status,
        payment_amount,
        {{ function('payment_method_group') }}(payment_method)
            as payment_method_group
    from payments
)

select * from grouped
