with source as (
    select * from {{ source('jaffle_shop', 'supplies') }}
),

transformed as (
    select
        ----------  text
        name as supply_name,

        ----------  booleans
        perishable as is_perishable_supply,

        ----------  ids
        id as supply_id,
        sku as product_id,
        {{ dbt_utils.generate_surrogate_key(['id', 'sku']) }} as supply_uuid,

        ----------  numerics
        (cost / 100.0) as supply_cost
    from source
),

final as (
    select
        supply_uuid,
        supply_id,
        product_id,
        supply_name,
        supply_cost,
        is_perishable_supply
    from transformed
)

select * from final
