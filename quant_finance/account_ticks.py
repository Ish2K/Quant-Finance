"""Stream NVDA bid/ask and account P&L via the native IB API."""

import os
from itertools import count

from ibapi.client import EClient
from ibapi.contract import Contract
from ibapi.wrapper import EWrapper

from .config import broker_address, load_settings


class AccountTicks(EWrapper, EClient):
    def __init__(self, account, symbols):
        EClient.__init__(self, self)
        self.account = account
        self.symbols = symbols
        self.ids = count(10)
        self.contracts = {}
        self.tick_symbols = {}

    def nextValidId(self, orderId):
        for symbol in self.symbols:
            contract = Contract()
            contract.symbol = symbol
            contract.secType = "STK"
            contract.exchange = "SMART"
            contract.currency = "USD"
            contract.primaryExchange = "NASDAQ"
            self.reqContractDetails(next(self.ids), contract)

    def contractDetails(self, reqId, contractDetails):
        self.contracts[reqId] = contractDetails.contract

    def contractDetailsEnd(self, reqId):
        contract = self.contracts.pop(reqId, None)
        if contract is None:
            print(f"No contract found for request {reqId}")
            return
        self.reqPnLSingle(next(self.ids), self.account, "", contract.conId)
        tick_id = next(self.ids)
        self.tick_symbols[tick_id] = contract.symbol
        self.reqTickByTickData(tick_id, contract, "BidAsk", 0, True)

    def pnlSingle(self, reqId, pos, dailyPnL, unrealizedPnL, realizedPnL, value):
        print(f"{reqId} position={pos} daily={dailyPnL} unrealized={unrealizedPnL} "
              f"realized={realizedPnL} value={value}")

    def tickByTickBidAsk(self, reqId, time, bidPrice, askPrice, bidSize, askSize, tickAttribBidAsk):
        print(f"{time} {self.tick_symbols[reqId]} bid={bidPrice} x {bidSize} "
              f"ask={askPrice} x {askSize}")


def main():
    load_settings()
    app = AccountTicks(os.environ["IB_ACCOUNT"], ["NVDA"])
    try:
        app.connect(*broker_address(trading=True), 4)
        app.run()
    finally:
        app.disconnect()


if __name__ == "__main__":
    main()
