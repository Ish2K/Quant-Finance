"""Redis transport shared by the prediction and execution processes."""

import json
import os

from redis import Redis

from .config import load_settings


def redis_client():
    return Redis(
        host=os.getenv("REDIS_HOST", "127.0.0.1"),
        port=int(os.getenv("REDIS_PORT", "6379")),
        password=os.getenv("REDIS_PASSWORD") or None,
    )


def publish(client, ticker, payload):
    client.publish(f"{ticker}_trade", json.dumps(payload))


def main():
    """Send a buy signal to any active MSFT trader."""
    load_settings()
    with redis_client() as client:
        publish(client, "MSFT", {"signal": 1})


if __name__ == "__main__":
    main()
