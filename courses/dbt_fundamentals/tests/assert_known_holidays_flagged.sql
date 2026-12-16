-- Known-answer test that runs in Snowflake against the table dbt actually built.
-- pytest checks the logic on your laptop. This test checks the `holidays` version
-- Snowflake really installed, because its Anaconda channel can lag behind PyPI.
-- Only rows for the active calendar are compared. Returns the wrong rows (0 = pass).

{{ config(enabled=target.type == 'snowflake') }}

with flagged as (
    select * from {{ ref('int_dates__flag_holidays') }}
),

expected as (
    select
        column1 as holiday_calendar,
        column2::date as date_day,
        column3 as expected_is_holiday
    from
        values
        ('US', '2020-07-03', true),     -- Saturday holiday, observed on Friday
        -- Thanksgiving: 4th Thursday of November
        ('US', '2020-11-26', true),
        ('US', '2020-11-27', false),
        ('NYSE', '2020-04-10', true),   -- Good Friday: market closed
        ('NYSE', '2020-10-12', false)   -- Columbus Day: market open
)

select
    expected.holiday_calendar,
    expected.date_day,
    expected.expected_is_holiday,
    flagged.is_holiday as actual_is_holiday
from expected
inner join flagged
    on
        flagged.date_day = expected.date_day
        and flagged.holiday_calendar = expected.holiday_calendar
where flagged.is_holiday != expected.expected_is_holiday
