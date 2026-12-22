with

-- Import CTEs

customers as (
    select * from {{ ref('dim_marketing__customers') }}
),

orders as (
    select * from {{ ref('fct_finance__orders') }}
),

-- Logical CTEs

customer_orders as (
    select
        orders.*,
        customers.customer_first_name,
        customers.customer_last_name,
        customers.first_order_date as fdos,
        case
            when customers.first_order_date = orders.order_placed_at
                then 'new'
            else 'return'
        end as nvsr
    from orders
    left join customers
        on orders.customer_id = customers.customer_id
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
