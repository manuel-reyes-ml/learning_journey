import pandas as pd
import pandas_market_calendars as mcal

from learning_journey.paths import MARKET_SEEDS_DIR

hol = mcal.get_calendar("NYSE").holidays().holidays
df = pd.DataFrame({"holiday_date": pd.to_datetime(hol)})
df = df[(df.holiday_date >= "2015-01-01") & (df.holiday_date <= "2030-12-31")]
df.to_csv(MARKET_SEEDS_DIR / "nyse_holidays.csv", index=False)
