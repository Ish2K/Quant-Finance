"""Display last trade prices for 30 seconds."""

import pandas as pd
from ib_insync import Stock

from .broker import connection
from .config import load_settings


def main():
    load_settings()
    prices = pd.DataFrame(index=["NVDA"], columns=["price"])

    def show_prices(tickers):
        for ticker in tickers:
            prices.loc[ticker.contract.symbol, "price"] = ticker.last
        print(prices)

    with connection(client_id=3) as ib:
        ib.pendingTickersEvent += show_prices
        for symbol in prices.index:
            ib.reqTickByTickData(Stock(symbol, "SMART", "USD"), "Last")
        ib.sleep(30)


if __name__ == "__main__":
    main()
