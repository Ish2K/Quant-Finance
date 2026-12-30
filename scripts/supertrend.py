"""Compatibility entry point for quant_finance.fyers_profile."""

import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quant_finance.fyers_profile import main


if __name__ == "__main__":
    main()
