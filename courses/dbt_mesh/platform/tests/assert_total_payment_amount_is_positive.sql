{{ config(enabled=false) }}

select
    order_id,
    subtotal
from {{ ref('stg_jaffle_shop__orders') }}
where subtotal < 0
