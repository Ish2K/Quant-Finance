"""Execute MSFT trade signals and publish sell targets after entry fills."""

import json
import time

from ib_insync import LimitOrder, MarketOrder, Stock, TagValue

from .broker import connection
from .config import load_settings
from .signals import publish, redis_client


def exit_signal(trade):
    if trade.orderStatus.status.lower() != "filled" or not trade.order.orderRef.startswith("f_"):
        return None

    executions = [fill.execution for fill in trade.fills]
    quantity = sum(item.shares for item in executions)
    if quantity <= 0:
        return None

    average = sum(item.shares * item.avgPrice for item in executions) / quantity
    return {
        "signal": "2",
        "execution_price": average,
        "quantity": quantity,
        "target": round(average * 1.001, 2),
    }


def build_order(data):
    signal = int(data["signal"])
    timestamp = int(time.time())
    if signal == 1:
        order = MarketOrder("BUY", 100, orderRef=f"f_{timestamp}")
        order.algoStrategy = "Adaptive"
        order.algoParams = [TagValue("adaptivePriority", "Urgent")]
        return order
    if signal == 2 and "quantity" in data and "target" in data:
        return LimitOrder("SELL", data["quantity"], data["target"], orderRef=f"l_{timestamp}")
    return None


def run(ib, client, ticker):
    contract = Stock(ticker, "SMART", "USD")

    def on_status(trade):
        if trade.contract.symbol == ticker:
            payload = exit_signal(trade)
            if payload:
                publish(client, ticker, payload)

    ib.orderStatusEvent += on_status
    with client.pubsub() as subscription:
        subscription.subscribe(f"{ticker}_trade")
        while ib.isConnected():
            # Let IB process fills even when Redis is idle.
            ib.sleep(0.1)
            message = subscription.get_message(ignore_subscribe_messages=True)
            if message:
                order = build_order(json.loads(message["data"]))
                if order is None:
                    print("Invalid signal")
                    continue
                ib.placeOrder(contract, order)


def main():
    load_settings()
    with connection(client_id=4, trading=True) as ib, redis_client() as client:
        run(ib, client, "MSFT")


if __name__ == "__main__":
    main()
