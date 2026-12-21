with

-- Import CTEs

customers as (
    select * from {{ ref('dim_marketing__customers') }}
),

orders as (
    select * from {{ ref('fct_orders') }}
),

-- Logical CTEs

paid_orders as (
    select
        orders.order_id,
        orders.customer_id,
        orders.order_placed_at,
        orders.order_status,
        orders.total_amount_paid,
        orders.payment_finalized_date,
        customers.customer_first_name,
        customers.customer_last_name
    from orders
    left join customers
        on orders.customer_id = customers.customer_id
),

acc_value as (
    select
        p.order_id,
        sum(t2.total_amount_paid) as customer_lifetime_value
    from paid_orders as p
    left join
        paid_orders as t2
        on p.customer_id = t2.customer_id and p.order_id >= t2.order_id
    group by 1
    order by 1
),

windowed as (
    select
        paid_orders.*,
        acc_value.customer_lifetime_value,
        customers.first_order_date as fdos,
        row_number() over (order by paid_orders.order_id) as transaction_seq,
        row_number()
            over (
                partition by paid_orders.customer_id
                order by paid_orders.order_id
            ) as customer_sales_seq,
        case
            when customers.first_order_date = paid_orders.order_placed_at
                then 'new'
            else 'return'
        end as nvsr
    from paid_orders
    left join customers
        on paid_orders.customer_id = customers.customer_id
    left outer join acc_value
        on paid_orders.order_id = acc_value.order_id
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
    from windowed
)

-- Simple Select Statement

select * from final
