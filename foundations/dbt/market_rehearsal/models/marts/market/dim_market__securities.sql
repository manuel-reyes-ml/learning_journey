-- Type 2 dimension over the snapshot. Consumers read this, never the snapshot:
-- the snapshot keeps dbt's column names, this model gives them business names
-- and adds the flags people actually filter on.
with versions as (
    select * from {{ ref('snap_market__security_master') }}
),

flagged as (
    select
        *,
        -- dbt writes dbt_is_deleted as the text 'True' / 'False'; cast once, here.
        cast(dbt_is_deleted as boolean) as is_deleted
    from versions
),

-- Every column is cast in the final select, for the same reason as
-- fct_market__rvol: the contract checks exact types.
casted as (

    select
        flagged.is_deleted,
        cast(flagged.dbt_scd_id as varchar) as security_version_id,
        cast(flagged.security_id as varchar) as security_id,
        cast(flagged.ticker as varchar) as ticker,
        cast(flagged.security_name as varchar) as security_name,
        cast(flagged.sector as varchar) as sector,
        cast(flagged.exchange as varchar) as exchange,
        cast(flagged.listing_status as varchar) as listing_status,
        -- Clock 1, the vendor's: when this version became true in the world.
        cast(flagged.dbt_valid_from as timestamp) as valid_from,
        cast(flagged.dbt_valid_to as timestamp) as valid_to,
        -- Clock 2, yours: when you could first have known it. A change arrives with
        -- the load that carried it (_loaded_at). A deleted marker copies the old
        -- row's _loaded_at, so its knowledge time is the run that noticed the gap.
        cast(
            case
                when flagged.is_deleted then flagged.dbt_valid_from
                else flagged._loaded_at
            end as timestamp
        ) as known_from,
        -- Current = the open version, and not a deleted marker. A security the
        -- vendor reports as delisted IS current: listing_status says so.
        (
            flagged.dbt_valid_to = {{ var('snapshot_valid_to_current') }}
            and not flagged.is_deleted
        ) as is_current
    from flagged
)

select
    security_version_id,
    security_id,
    ticker,
    security_name,
    sector,
    exchange,
    listing_status,
    valid_from,
    valid_to,
    known_from,
    is_deleted,
    is_current
from casted
