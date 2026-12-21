with

-- Import CTEs

customers as (
    select * from {{ ref('dim_marketing__customers') }}
),

orders as (
    select * from {{ ref('fct_orders') }}
),

-- Logical CTEs

acc_total as (
    select
        order_id,
        customer_id,
        order_placed_at,
        order_status,
        total_amount_paid,
        payment_finalized_date,
        sum(total_amount_paid) over (
            partition by customer_id
            order by order_placed_at
        ) as customer_lifetime_value
    from orders
    order by 1
),

order_sequences as (
    select
        acc_total.*,
        row_number() over (order by acc_total.order_id) as transaction_seq,
        row_number() over (
            partition by acc_total.customer_id
            order by acc_total.order_id
        ) as customer_sales_seq
    from acc_total
    order by 1
),

customer_orders as (
    select
        order_sequences.*,
        customers.customer_first_name,
        customers.customer_last_name,
        customers.first_order_date as fdos,
        case
            when customers.first_order_date = order_sequences.order_placed_at
                then 'new'
            else 'return'
        end as nvsr
    from order_sequences
    left join customers
        on order_sequences.customer_id = customers.customer_id
    order by 1
),

-- Final CTE

final as (
    select
        order_id,
        customer_id,
        order_placed_at,
        order_status,
        total_amount_paid,
        payment_finalized_date,
        customer_first_name,
        customer_last_name,
        transaction_seq,
        customer_sales_seq,
        nvsr,
        customer_lifetime_value,
        fdos
    from customer_orders
)

-- Simple Select Statement

select * from final
