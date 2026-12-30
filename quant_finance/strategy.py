"""Compute model inputs and publish predictions from Redis bar messages."""

import json
import os
import pickle

import numpy as np
import pandas as pd

from .config import ROOT, load_settings
from .signals import publish, redis_client

# The model expects this exact column order.
FEATURES = [
    "volume", "rsi",
    "log_return_lag_36", "returns_lag_36",
    "log_return_lag_24", "returns_lag_24",
    "log_return_lag_12", "returns_lag_12",
    "bb_lowerband_36", "low_36",
]


def prepare_features(bars):
    import pandas_ta as ta

    frame = pd.DataFrame(bars).copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.set_index("date")
    close = frame["close"]
    if len(close) <= 36:
        return pd.DataFrame(columns=FEATURES, index=frame.index[:0])

    for lag in (12, 24, 36):
        frame[f"log_return_lag_{lag}"] = np.log(close / close.shift(lag))
        frame[f"returns_lag_{lag}"] = close.pct_change(lag)

    frame["low_36"] = close.rolling(36).min()
    frame["bb_lowerband_36"] = ta.bbands(close, length=36).iloc[:, 0]
    frame["rsi"] = ta.rsi(close, length=14)
    return frame[FEATURES].dropna()


class Strategy:
    def __init__(self, ticker, model_path):
        self.ticker = ticker
        with open(model_path, "rb") as model_file:
            self.model = pickle.load(model_file)

    processData = staticmethod(prepare_features)

    def run(self):
        with redis_client() as client, client.pubsub() as subscription:
            subscription.subscribe(self.ticker)
            for message in subscription.listen():
                if message["type"] != "message":
                    continue
                features = prepare_features(json.loads(message["data"])["bars"])
                if not features.empty:
                    signal = self.model.predict(features)[-1]
                    publish(client, self.ticker, {"signal": str(signal)})


def main():
    load_settings()
    path = os.getenv("MODEL_PATH") or ROOT / "models" / "MSFT_model.pkl"
    Strategy("MSFT", path).run()


if __name__ == "__main__":
    main()
