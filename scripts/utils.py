"""Compatibility entry point for quant_finance.broker."""

import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from quant_finance.broker import historical_bars


def loadDataIBKR(ib, symbol, endDateTime, durationStr, barSizeSetting, whatToShow,
                 useRTH, formatDate, keepUpToDate):
    return historical_bars(
        ib, symbol, endDateTime, durationStr, barSizeSetting, whatToShow,
        useRTH, formatDate, keepUpToDate,
    )
