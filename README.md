# Quant Finance

Research notebooks live in `notebooks/`. The Python tools live in
`quant_finance/`, with compatibility launchers in `scripts/`,
`ibkr_tick_strat/strat.py` and `test.py`. Importing a module does not start
a broker session, publish a signal or write to a database.

## Setup

Run commands from the repository root. The offline tests were run with Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env` if you do not already have one. Fill in only the
settings for the tools you use. Existing environment variables take precedence.
The native account monitor also needs the IBKR Python API (`ibapi`).
Notebook dependencies vary by analysis.

## Market data and profiles

Start TWS or IB Gateway with API access enabled for the IBKR commands.
Check the configured host, ports and account before connecting.

| Command | Purpose | Legacy path |
| --- | --- | --- |
| `python -m quant_finance.vix` | Read a VIX quote | `scripts/vix.py` |
| `python -m quant_finance.bars` | Print NVDA five-second bars until 16:00 Eastern | `scripts/tickData.py` |
| `python -m quant_finance.ticks` | Print NVDA last trades for 30 seconds | `ibkr_tick_strat/strat.py` |
| `python -m quant_finance.account_ticks` | Monitor NVDA quotes and P&L for IB_ACCOUNT | `test.py` |
| `python -m quant_finance.fyers_profile` | Read a FYERS profile using FYERS_CLIENT_ID and FYERS_ACCESS_TOKEN | `scripts/supertrend.py` |

Bars and ticks share client ID 3 on IB_DATA_PORT. The account monitor and
trader share client ID 4 on IB_TRADING_PORT. Run one command per client ID
on a given port at a time.

## Redis and order execution

**The trader can place real orders.** Verify the connected account in TWS.
The configured port alone does not guarantee paper trading.

- `python -m quant_finance.strategy` reads JSON from the Redis channel
  `MSFT`. Each message needs a `bars` array with at least 37 chronological
  observations containing `date`, `close` and `volume`. Provide a separate
  publisher. The NVDA display commands only print data. Load only a trusted
  pickle from `MODEL_PATH` or `models/MSFT_model.pkl`. The model and its
  training environment are required for compatible predictions.
- `python -m quant_finance.trader` listens on `MSFT_trade`. Signal 1 submits
  an adaptive market buy for 100 shares. A filled entry publishes signal 2
  with quantity and a target 0.1% above the calculated average. The trader
  uses these fields for a limit sell. Redis Pub/Sub does not replay missed
  messages.
- `python -m quant_finance.signals` publishes **one buy signal** to
  `MSFT_trade`. Any active trader on this channel can act on it.

The original launchers are `scripts/strategy.py`, `scripts/trader.py` and
`scripts/tradeGenerator.py`, respectively.

## PostgreSQL import

Set `DATABASE_URL` to the destination PostgreSQL connection string.
`python -m quant_finance.import_stocks` (formerly `scripts/db_populator.py`)
appends CSV files from `data/Indian_stocks/` to `indian_stocks_2`. The default
filename cutoff is exclusive and preserves the previous resume point,
`MINDACORP_minute.csv`. Use `--directory` and `--after` to change the inputs.
Each file commits separately. Repeating an import can duplicate rows.

## Offline tests

```powershell
python -m unittest discover -s tests -v
```

The root `test.py` launches the native IBKR monitor. Use the command above
to run the tests without external services.
