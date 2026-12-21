with raw as (
    select * from {{ source('stripe', 'payment') }}
),


transformed as (
    select
        status as payment_status,
        _batched_at,
        _source_file,
        id as payment_id,
        orderid as order_id,
        paymentmethod as payment_method,
        created as created_at,
        -- amount is stored in cents, convert it to dollars
        {{ cents_to_dollars('amount', 4) }} as payment_amount
    from raw
)

select * from transformed
