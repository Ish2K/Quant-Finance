"""Fetch the authenticated FYERS profile."""

import os

from .config import load_settings


def main():
    from fyers_apiv3 import fyersModel

    load_settings()
    client = fyersModel.FyersModel(
        client_id=os.environ["FYERS_CLIENT_ID"],
        token=os.environ["FYERS_ACCESS_TOKEN"],
        is_async=False,
        log_path="",
    )
    print(client.get_profile())


if __name__ == "__main__":
    main()
