with

-- Import CTEs

customers as (
    select * from {{ ref('stg_jaffle_shop__customers') }}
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

x as (
    select
        p.order_id,
        sum(t2.total_amount_paid) as clv_bad
    from paid_orders as p
    left join
        paid_orders as t2
        on p.customer_id = t2.customer_id and p.order_id >= t2.order_id
    group by 1
    order by 1
),

customer_orders as (
    select
        customers.customer_id,
        min(orders.order_placed_at) as first_order_date,
        max(orders.order_placed_at) as most_recent_order_date,
        count(orders.order_id) as number_of_orders
    from customers
    left join orders
        on customers.customer_id = orders.customer_id
    group by 1
),

windowed as (
    select
        p.*,
        x.clv_bad as customer_lifetime_value,
        c.first_order_date as fdos,
        row_number() over (order by p.order_id) as transaction_seq,
        row_number()
            over (partition by p.customer_id order by p.order_id)
            as customer_sales_seq,
        case
            when c.first_order_date = p.order_placed_at
                then 'new'
            else 'return'
        end as nvsr
    from paid_orders as p
    left join customer_orders as c
        on p.customer_id = c.customer_id
    left outer join x
        on p.order_id = x.order_id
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

-- Simple Select Statment

select * from final
