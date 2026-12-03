-- Return records where is_holiday is False for a real holiday.

with dates_calendar as (
    select * from {{ ref('dim_core__dates') }}
)

select *

from dates_calendar
where
    date_day = '2020-01-02'
    and is_holiday = true
