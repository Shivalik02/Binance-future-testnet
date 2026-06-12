# Binance Futures Testnet Trading Bot

A small Python CLI that places signed MARKET, LIMIT, and STOP_LIMIT orders on
Binance USD-M Futures Testnet. It uses direct REST calls so request signing,
logging, validation, and error handling remain easy to review.

> This application is configured for testnet only. Do not use production API
> credentials.

Requires Python 3.10 or newer.

## Features

- MARKET and LIMIT orders with BUY and SELL sides
- STOP_LIMIT order support as the optional bonus feature
- Reusable client, order model, validation, logging, and CLI modules
- HMAC SHA-256 signed REST requests to `https://testnet.binancefuture.com`
- Clear request summaries, response details, and success/failure messages
- Rotating request, response, and error log file with no API secrets or signatures
- Specific handling for invalid input, API errors, timeouts, and network failures
- `--dry-run` mode for credential-free validation and demonstrations

## Project structure

```text
trading_bot/
  bot/
    client.py          # Signed Binance REST client
    exceptions.py      # Application-specific errors
    logging_config.py  # Rotating file logger
    orders.py          # Validated order model/API parameters
    validators.py      # Input normalization and validation
  cli.py               # argparse CLI
tests/                 # unittest test suite
logs/                  # Generated order logs
```

## Setup

1. Create and activate a Binance Futures Testnet account and generate API
   credentials.
2. Create a virtual environment and install the dependency:

```bash
python -m venv .venv
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate

python -m pip install -r requirements.txt
```

3. Set testnet credentials as environment variables.

Windows PowerShell:

```powershell
$env:BINANCE_API_KEY="your_testnet_api_key"
$env:BINANCE_API_SECRET="your_testnet_api_secret"
```

macOS/Linux:

```bash
export BINANCE_API_KEY="your_testnet_api_key"
export BINANCE_API_SECRET="your_testnet_api_secret"
```

Do not commit credentials. `.env.example` documents the supported variables,
but this dependency-light application intentionally reads them from the process
environment rather than loading `.env` automatically.

## Usage

Run commands from the repository root.

MARKET BUY:

```bash
python -m trading_bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

LIMIT SELL:

```bash
python -m trading_bot --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 120000
```

STOP_LIMIT SELL bonus order:

```bash
python -m trading_bot --symbol BTCUSDT --side SELL --type STOP_LIMIT --quantity 0.001 --price 90000 --stop-price 90500
```

Validate without sending an order:

```bash
python -m trading_bot --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 --dry-run
```

See every option:

```bash
python -m trading_bot --help
```

Example output:

```text
Order request summary:
  symbol: BTCUSDT
  side: BUY
  type: MARKET
  quantity: 0.001
Order response details:
  orderId: 123456789
  status: FILLED
  symbol: BTCUSDT
  side: BUY
  type: MARKET
  executedQty: 0.001
  avgPrice: 105000.00
SUCCESS: Order submitted to Binance Futures Testnet.
```

## Logging

By default, logs are written to `logs/trading_bot.log` and rotated at 1 MB.
Every API request, response, and handled error is logged. API keys, API secrets,
and signatures are never logged.

The repository includes `logs/dry_run_examples.log` to demonstrate the format.
Its entries are explicitly marked as dry runs and do not satisfy the requirement
for successfully submitted testnet-order logs.

Before submitting this project, use testnet credentials to place at least one
MARKET order and one LIMIT order, then include the resulting
`logs/trading_bot.log`. The log file is ignored by default to prevent accidental
commits; force-add only the reviewed testnet log if submitting through Git:

```bash
git add -f logs/trading_bot.log
```

## Tests

The test suite does not make network requests:

```bash
python -m unittest discover -v
```

## Assumptions and design notes

- The requested task URL, `https://testnet.binancefuture.com`, is fixed for all
  CLI API interactions.
- The account uses Binance's default one-way position mode. Hedge mode would
  require a `positionSide` input.
- Quantity is the base-asset amount accepted by Binance for the selected symbol.
- Basic input shape and positivity are validated locally. Binance remains the
  source of truth for live symbol availability, tick size, step size, minimum
  notional, account balance, and order-trigger rules.
- LIMIT and STOP_LIMIT orders default to `GTC`; `--time-in-force IOC` and `FOK`
  are also accepted.
- Binance's Futures API type for a stop-limit order is `STOP`, so CLI
  `STOP_LIMIT` is mapped to that API value and sent through the current
  `/fapi/v1/algoOrder` conditional-order endpoint.
- A Binance HTTP 503 "unknown error" can mean execution status is unknown. The
  error message explicitly warns the operator to verify the order before retrying.

## Security

Use restricted testnet credentials only. Keep secrets in environment variables,
review log files before sharing, and never commit a real secret or a production
API key.
