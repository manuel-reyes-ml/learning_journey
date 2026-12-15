{{ config(materialized="table") }}

with spine as (
    {{ dbt_utils.date_spine(
        datepart="day",
        start_date="cast('2026-01-01' as timestamp)",
        end_date="cast('2027-01-01' as timestamp)"
    ) }}
)

select cast(date_day as date) as date_day
from spine


-- end_date= is exclusive
