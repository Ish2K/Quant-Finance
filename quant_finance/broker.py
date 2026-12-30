"""Common IB connection lifetime and stock data requests."""

from contextlib import contextmanager

from ib_insync import IB, Stock

from .config import broker_address


@contextmanager
def connection(client_id, *, trading=False):
    ib = IB()
    try:
        ib.connect(*broker_address(trading=trading), clientId=client_id)
        yield ib
    finally:
        ib.disconnect()


def historical_bars(ib, symbol, end="", duration="100 S", size="5 secs",
                    show="TRADES", regular_hours=False, date_format=2, live=True):
    return ib.reqHistoricalData(
        Stock(symbol, "SMART", "USD"),
        endDateTime=end,
        durationStr=duration,
        barSizeSetting=size,
        whatToShow=show,
        useRTH=regular_hours,
        formatDate=date_format,
        keepUpToDate=live,
    )
