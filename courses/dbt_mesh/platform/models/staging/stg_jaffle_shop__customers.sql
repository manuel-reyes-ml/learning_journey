with source as (
    select * from {{ source('jaffle_shop', 'customers') }}
),

transformed as (
    select
        id as customer_id,
        name as customer_name
    from source
)

select * from transformed
