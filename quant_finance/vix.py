"""Read a VIX quote from IBKR."""

from ib_insync import Index

from .broker import connection
from .config import load_settings


def main():
    load_settings()
    with connection(client_id=1) as ib:
        ticker = ib.reqMktData(Index("VIX", "CBOE"))
        ib.sleep(2)
        print(f"VIX Last Price: {ticker.last}")


if __name__ == "__main__":
    main()
