with source as (
    select * from {{ source('jaffle_shop', 'stores') }}
),

transformed as (
    select
        id as location_id,
        name as location_name,
        tax_rate,
        opened_at as location_opened_at
    from source
)

select * from transformed
