-- Public date dimension. Written in SQL on purpose: it carries the contract the
-- Python model cannot have, and it adds the weekday logic SQL handles well.

{{ config(enabled=target.type == 'snowflake') }}

with flagged_dates as (
    select * from {{ ref('int_dates__flag_holidays') }}
),

with_weekends as (
    select
        date_day,
        is_holiday,
        holiday_name,
        holiday_calendar,
        dayofweekiso(date_day) in (6, 7) as is_weekend
    from flagged_dates
)

select
    date_day,
    is_weekend,
    is_holiday,
    holiday_name,
    holiday_calendar,
    not(is_weekend or is_holiday) as is_business_day
from with_weekends
