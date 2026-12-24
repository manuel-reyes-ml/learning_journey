with source as (
    select * from {{ source('jaffle_shop', 'customers') }}
),

transformed as (
    select
        ----------  ids
        id as customer_id,

        ----------  text
        name as customer_name
    from source
)

select * from transformed
