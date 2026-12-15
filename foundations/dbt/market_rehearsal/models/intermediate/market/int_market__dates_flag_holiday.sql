with dates as (
    select * from {{ ref('int_market__all_dates') }}
),

holidays as (
    select holiday_date
    from {{ ref('nyse_holidays') }}
)

select
    d.*,
    h.holiday_date is not null as is_holiday,
    dayofweek(d.date_day) in (0, 6) as is_weekend,
    not(h.holiday_date is not null or dayofweek(d.date_day) in (0, 6)) as is_trading_day
from dates as d
left join holidays as h
    on d.date_day = h.holiday_date
