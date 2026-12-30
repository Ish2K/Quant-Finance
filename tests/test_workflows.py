import json
import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from quant_finance import bars, broker, import_stocks, strategy, trader
from quant_finance.signals import publish


class MarketDataTests(unittest.TestCase):
    def test_close_boundary(self):
        for hour, seconds in [(15, 3600), (16, 0), (17, 0)]:
            self.assertEqual(bars.seconds_to_close(datetime(2025, 1, 2, hour)), seconds)

    def test_disconnect_on_error(self):
        with patch.object(broker, "IB") as factory:
            with self.assertRaises(ValueError):
                with broker.connection(1):
                    raise ValueError("data unavailable")
            factory.return_value.disconnect.assert_called_once()

    def test_historical_parameters(self):
        ib = MagicMock()
        broker.historical_bars(ib, "ABC", duration="1 D", live=False)
        args, kwargs = ib.reqHistoricalData.call_args
        self.assertEqual(args[0].symbol, "ABC")
        self.assertEqual(kwargs["durationStr"], "1 D")
        self.assertFalse(kwargs["keepUpToDate"])


class TradingTests(unittest.TestCase):
    def test_redis_message_reaches_broker_once(self):
        ib = MagicMock()
        ib.isConnected.side_effect = [True, True, False]
        client = MagicMock()
        subscription = client.pubsub.return_value.__enter__.return_value
        subscription.get_message.side_effect = [None, {"data": b'{"signal": "1"}'}]

        trader.run(ib, client, "MSFT")

        subscription.subscribe.assert_called_once_with("MSFT_trade")
        self.assertEqual(ib.sleep.call_count, 2)
        ib.placeOrder.assert_called_once()
        contract, order = ib.placeOrder.call_args.args
        self.assertEqual((contract.symbol, order.action), ("MSFT", "BUY"))

    def test_features(self):
        rows = [{"date": i, "close": 100.0 + i, "volume": i} for i in range(50)]
        self.assertTrue(strategy.prepare_features(rows[:30]).empty)
        frame = strategy.prepare_features(rows)
        self.assertEqual(list(frame), [
            "volume", "rsi", "log_return_lag_36", "returns_lag_36",
            "log_return_lag_24", "returns_lag_24", "log_return_lag_12",
            "returns_lag_12", "bb_lowerband_36", "low_36",
        ])
        self.assertEqual(len(frame), 14)
        self.assertAlmostEqual(frame.iloc[0]["returns_lag_36"], 0.36)

    def test_entry_and_exit(self):
        entry = trader.build_order({"signal": 1})
        self.assertEqual((entry.action, entry.totalQuantity), ("BUY", 100))
        trade = SimpleNamespace(
            order=entry,
            orderStatus=SimpleNamespace(status="Filled"),
            fills=[SimpleNamespace(execution=SimpleNamespace(shares=q, avgPrice=p))
                   for q, p in [(25, 100), (75, 104)]],
        )
        payload = trader.exit_signal(trade)
        self.assertEqual(payload["execution_price"], 103)
        order = trader.build_order(payload)
        self.assertEqual((order.action, order.totalQuantity, order.lmtPrice), ("SELL", 100, 103.1))
        trade.order = order
        self.assertIsNone(trader.exit_signal(trade))

    def test_incomplete_exit(self):
        self.assertIsNone(trader.build_order({"signal": "2"}))

    def test_channel(self):
        client = MagicMock()
        publish(client, "MSFT", {"signal": 1})
        client.publish.assert_called_once_with("MSFT_trade", json.dumps({"signal": 1}))


class ImportTests(unittest.TestCase):
    def test_batch_preserves_text(self):
        with TemporaryDirectory() as directory, patch.object(import_stocks, "execute_values") as batch:
            path = Path(directory) / "ABC_minute.csv"
            path.write_text("Name,Close\nO'Brien,\n", encoding="utf8")
            import_stocks.import_file(MagicMock(), path)
            self.assertEqual(list(batch.call_args.args[2]), [("O'Brien", "None", "ABC")])
