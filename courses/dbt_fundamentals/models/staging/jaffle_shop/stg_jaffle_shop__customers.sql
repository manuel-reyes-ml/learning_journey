with raw as (
    select * from {{ source('jaffle_shop', 'customers') }}
),

transformed as (
    select
        id as customer_id,
        first_name,
        last_name,
        _etl_loaded_at
    from raw
)

select * from transformed
