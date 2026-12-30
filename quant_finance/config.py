"""Shared paths and runtime configuration."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_settings():
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")


def broker_address(*, trading=False):
    key, default = ("IB_TRADING_PORT", "7497") if trading else ("IB_DATA_PORT", "7496")
    return os.getenv("IB_HOST", "127.0.0.1"), int(os.getenv(key, default))
