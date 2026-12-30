"""Stream five-second NVDA bars until 16:00 Eastern time."""

import time
from datetime import datetime

import pandas as pd
import pytz
from ib_insync import util

from .broker import connection, historical_bars
from .config import load_settings

EASTERN = pytz.timezone("US/Eastern")


def seconds_to_close(now):
    close = now.replace(hour=16, minute=0, second=0, microsecond=0)
    return max(0, (close - now).total_seconds())


def print_latest(bars, has_new_bar):
    if has_new_bar and bars:
        frame = util.df([bars[-1]])
        frame["date"] = pd.to_datetime(frame["date"], utc=True).dt.tz_convert(EASTERN)
        print(frame)


def main():
    load_settings()
    while seconds_to_close(datetime.now(EASTERN)):
        try:
            with connection(client_id=3) as ib:
                ib.barUpdateEvent += print_latest
                historical_bars(ib, "NVDA")
                while ib.isConnected():
                    remaining = seconds_to_close(datetime.now(EASTERN))
                    if not remaining:
                        return
                    ib.sleep(min(5, remaining))
        except OSError as error:
            print(f"IBKR connection failed: {error}")
        time.sleep(min(5, seconds_to_close(datetime.now(EASTERN))))


if __name__ == "__main__":
    main()
