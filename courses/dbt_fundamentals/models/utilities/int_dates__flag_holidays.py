"""Flag every day in ``all_dates`` as a holiday, or not.

Why this is a Python model and not SQL
--------------------------------------
Holiday rules are not a fixed list of dates. Thanksgiving is the 4th Thursday of
November, and a holiday that falls on a weekend is often *observed* on a weekday.
The maintained ``holidays`` library already encodes those rules, so Python adds
something SQL cannot do cleanly. Everything SQL does well (the date spine,
weekends, business days) stays in SQL.

How it runs on Snowflake
------------------------
dbt wraps this file in a Snowpark stored procedure that runs inside Snowflake.
``dbt.ref()`` returns a *lazy* Snowpark DataFrame: no rows are pulled into Python
memory. Python only builds a tiny holiday lookup (about a dozen rows a year), sends it
to Snowflake with ``session.create_dataframe``, and Snowflake does the join.
dbt then saves the returned DataFrame as a table.
"""

from collections.abc import Callable, Iterable
from datetime import date
from typing import TYPE_CHECKING, cast

import holidays
from snowflake.snowpark import DataFrame, Session
from snowflake.snowpark import functions as F
from snowflake.snowpark.types import DateType, StringType, StructField, StructType

if TYPE_CHECKING:  # False when the model runs: Snowflake never imports this
    from learning_journey.typings.dbt_python_model import DbtObj

# Each calendar answers a different business question.
#   US   = federal holidays, plus the weekday each one is "observed" on.
#   NYSE = days the stock market is closed (adds Good Friday, drops Columbus and
#          Veterans Day).
# Not yet: "FED" (Federal Reserve / FedACH closures, where a Saturday holiday is
# NOT moved to Friday) needs holidays >= 0.109. Snowflake's Anaconda channel
# lists 0.107 (checked 2 Dec 2026), so add it here once the channel catches up.
CALENDARS: dict[str, Callable[[Iterable[int]], holidays.HolidayBase]] = {
    "US": lambda years: holidays.country_holidays("US", years=years),
    "NYSE": lambda years: holidays.financial_holidays("NYSE", years=years),
}

# Explicit schema for the lookup: no type guessing, and a stable shape to join on.
HOLIDAY_SCHEMA: StructType = StructType(
    [
        StructField("HOLIDAY_DATE", DateType(), nullable=False),
        StructField("HOLIDAY_NAME", StringType(), nullable=False),
    ],
)


def build_holiday_rows(
    calendar: str, first_year: int, last_year: int
) -> list[tuple[date, str]]:
    """Return one ``(holiday_date, holiday_name)`` row per holiday date, sorted.

    The ``holidays`` object is a dict keyed by date. When two holidays share a
    date, the library joins their names into one value, so each date appears
    once. That keeps the join below from duplicating rows.

    Raises:
        ValueError: if ``calendar`` is not one of ``CALENDARS``.
    """
    if calendar not in CALENDARS:
        raise ValueError(
            f"Unsopported holiday_calendar {calendar!r}; expected one of {sorted(CALENDARS)}"
        )
    lookup = CALENDARS[calendar](range(first_year, last_year + 1))
    return sorted(lookup.items())


# dbt can't save a Polars table on Snowflake. On Snowflake, dbt only accepts a
# Snowpark or pandas DataFrame as the model's output.
#
# All python models need to be defined with this specific syntax.
def model(
    dbt: "DbtObj", session: Session
) -> DataFrame:  # quotes: Snowflake runs Python 3.12
    """Entry point dbt calls. Returns a Snowpark DataFrame (lazy, runs in Snowflake)."""
    dbt.config(
        materialized="table",  # Python models build tables (or incremental), never views
        python_version="3.12",  # pin the runtime; dbt's default (3.10) is deprecated on Snowflake
        # Pin to a version Snowflake actually lists (information_schema.packages),
        # and run pytest against the same pin so laptop and warehouse agree.
        packages=["holidays==0.107"],
    )

    # dbt reads this call while parsing the project, so the key must be a literal
    # string. The value comes from `meta` in the model's YAML.
    calendar: str = dbt.config.meta_get("holiday_calendar", "US")

    dates = dbt.ref("all_dates")  # lazy: nothing has run yet

    # One tiny aggregate query: which years does the spine cover? Deriving them
    # from the data keeps all_dates the single source of truth for the range.
    bounds = dates.select(F.min("DATE_DAY"), F.max("DATE_DAY")).collect()[0]

    # A Snowpark Row carries no column types, so cast() tells the checker what we expect.
    first_day, last_day = cast("tuple[date | None, date | None]", tuple(bounds))
    if first_day is None or last_day is None:
        raise ValueError(
            "all_dates is empty; refusing to build a holiday calendar from nothing"
        )

    # Python builds the holiday list with the holidays library (about a dozen rows a year) with
    # a fixed schema, and session.create_dataframe sends it to Snowflake.
    holiday_df = session.create_dataframe(
        build_holiday_rows(calendar, first_day.year, last_day.year),
        schema=HOLIDAY_SCHEMA,
    )

    # dbt's own docs use holidays as their example, but they convert the whole table to pandas
    # and run a function on each value. The same page warns that pandas runs on a single machine
    # and can't use the warehouse's parallel compute. My version keeps the data in Snowflake and
    # uses Python only for the holiday rules, which SQL can't handle cleanly
    # (Thanksgiving is the 4th Thursday, weekend holidays shift to a weekday).

    # LEFT join: every date survives, and holidays light up where they match.
    # Snowflake does a left join, and IS_HOLIDAY is true where a holiday
    # date matched. Every output column is named explicitly.
    flagged = dates.join(
        holiday_df, dates.col("DATE_DAY") == holiday_df.col("HOLIDAY_DATE"), how="left"
    )

    # Name every output column explicitly, so the table's shape never depends on
    # whatever the inputs happen to carry.
    #
    # In dbt you always need to return your data frame at the end of your models.
    return flagged.select(
        dates.col("DATE_DAY").alias("DATE_DAY"),
        holiday_df.col("HOLIDAY_DATE").is_not_null().alias("IS_HOLIDAY"),
        holiday_df.col("HOLIDAY_NAME").alias("HOLIDAY_NAME"),
        F.lit(calendar).alias("HOLIDAY_CALENDAR"),
    )
