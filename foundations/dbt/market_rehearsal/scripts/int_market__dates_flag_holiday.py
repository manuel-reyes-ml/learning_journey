""" """

# dbt v2.0 does not run Python models yet. This was reworked as
# an SQL model 'dim_market__dates_flag_holiday.sql' in marts.

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import date
from typing import TYPE_CHECKING, Any, Final

import holidays
import polars as pl

if TYPE_CHECKING:
    from learning_journey.typings.dbt_python_model import DbtObj

CALENDARS: Final[dict[str, Callable[[Iterable[int]], holidays.HolidayBase]]] = {
    "US": lambda years: holidays.country_holidays("US", years=years),
    "NYSE": lambda years: holidays.financial_holidays("NYSE", years=years),
    "FED": lambda years: holidays.financial_holidays("FED", years=years),
}

HOLIDAY_SCHEMA: Final[dict[str, Any]] = {"holiday_date": pl.Date, "holiday_name": pl.String}


def build_holiday_rows(calendar: str, first_year: int, last_year: int) -> list[tuple[date, str]]:
    """Return one ``(holiday_date, holiday_name)`` row per holiday date, sorted."""
    if calendar not in CALENDARS:
        raise ValueError(
            f"Unsupported holiday_calendar {calendar!r}; expected one of {sorted(CALENDARS)}"
        )
    return sorted(CALENDARS[calendar](range(first_year, last_year + 1)).items())


def model(dbt: DbtObj, session: object) -> pl.DataFrame:
    dbt.config(materialized="table")
    calendar = dbt.config.meta_get("holiday_calendar", "US")

    dates = dbt.ref("int_market__all_dates").to_polars()

    # Alias both: min() and max() would otherwise both be named "date_day".
    first_day, last_day = dates.select(
        pl.col("date_day").min().alias("first_day"),
        pl.col("date_day").max().alias("last_day"),
    ).row(0)
    if first_day is None:
        raise ValueError("all_dates is empty; refusing to build a holiday calendar from nothing")

    holiday_df = pl.DataFrame(
        build_holiday_rows(calendar, first_day.year, last_day.year),
        schema=HOLIDAY_SCHEMA,
        orient="row",
    )

    return (
        dates.join(
            holiday_df,
            left_on="date_day",
            right_on="holiday_date",
            how="left",
            validate="m:1",  # Polars raises if a holiday date repeats (would duplicate days)
        )
        .with_columns(
            pl.col("holiday_name").is_not_null().alias("is_holiday"),
            pl.lit(calendar).alias("holiday_calendar"),
        )
        .select("date_day", "is_holiday", "holiday_name", "holiday_calendar")
    )
