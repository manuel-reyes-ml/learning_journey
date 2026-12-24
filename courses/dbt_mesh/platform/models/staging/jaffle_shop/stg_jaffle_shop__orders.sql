with source as (
    select * from {{ source('jaffle_shop', 'orders') }}
),

transformed as (
    select
        ----------  ids
        id as order_id,
        store_id as location_id,
        customer as customer_id,

        ---------- numerics
        (subtotal / 100.0) as subtotal,
        (tax_paid / 100.0) as tax_paid,
        (order_total / 100.0) as order_total,

        ---------- timestamps
        {{ dbt.date_trunc('day', 'ordered_at') }} as ordered_at
    from source
)

select * from transformed
