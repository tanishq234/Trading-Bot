
# Trading-Bot
A production-ready Python trading bot for Binance Futures Testnet that supports MARKET, LIMIT, and STOP_MARKET orders via CLI. Features secure API authentication, input validation, logging, error handling, and real-time order execution for automated crypto trading workflows.

# Binance Futures Testnet Trading Bot

A clean, production-quality Python CLI application that places **MARKET**, **LIMIT**, and **STOP_MARKET** orders on the [Binance Futures Testnet (USDT-M)](https://testnet.binancefuture.com).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST client (signing, HTTP, error handling)
│   ├── orders.py            # Order placement logic + OrderResult dataclass
│   ├── validators.py        # Input validation for all CLI parameters
│   └── logging_config.py   # Rotating file + console logger setup
├── cli.py                   # CLI entry point (argparse)
├── logs/
│   └── trading_bot.log      # Auto-created; rotates at 5 MB
├── .env.example             # Template for API credentials
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone / unzip the project

```bash
git clone https://github.com/<your-username>/trading-bot.git
cd trading_bot
```

### 2. Create a virtual environment (recommended)

```bash
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Register on Binance Futures Testnet

1. Visit <https://testnet.binancefuture.com>
2. Log in with your GitHub account.
3. Click **API Key** → **Create** to generate credentials.

### 5. Configure API credentials

Copy the example file and fill in your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```
BINANCE_API_KEY=<tdbQeJiznXWCG0ODWJ6RwO80xYYh2AGcCB5L42wqpcKCzGCJpRFXysy3DdLtY12J>
BINANCE_API_SECRET=<e4AslhOeBXSoEoybkQ50i6IbK9d1T5VWyj2aay6331pq7A0DKQEWtGAPtlnOtDKZ>
```

> **Alternatively**, pass `--api-key` and `--api-secret` directly on the command line (see examples below).

---

## How to Run

### General syntax

```bash
python cli.py --symbol <SYMBOL> --side <BUY|SELL> --type <MARKET|LIMIT|STOP_MARKET> \
              --quantity <QTY> [--price <PRICE>] [--stop-price <STOP_PRICE>] \
              [--log-level <DEBUG|INFO|WARNING|ERROR>]
```

---

### Example 1 — MARKET BUY

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001
```

**Expected output:**

```
────────────────────────────────────────────────────
  ORDER REQUEST SUMMARY
────────────────────────────────────────────────────
  Type     : MARKET
  Symbol   : BTCUSDT
  Side     : BUY
  Quantity : 0.001
────────────────────────────────────────────────────

────────────────────────────────────────────────────
  ORDER RESULT
────────────────────────────────────────────────────
  Order ID    : 4185973826
  Symbol      : BTCUSDT
  Side        : BUY
  Type        : MARKET
  Status      : FILLED
  Orig Qty    : 0.001
  Executed Qty: 0.001
  Avg Price   : 67432.10
  Price       : 0
────────────────────────────────────────────────────

✅  Order placed successfully!
```

---

### Example 2 — LIMIT SELL

```bash
python cli.py \
  --symbol BTCUSDT \
  --side SELL \
  --type LIMIT \
  --quantity 0.001 \
  --price 70000
```

---

### Example 3 — MARKET SELL on ETHUSDT

```bash
python cli.py \
  --symbol ETHUSDT \
  --side SELL \
  --type MARKET \
  --quantity 0.01
```

---

### Example 4 — STOP_MARKET BUY (bonus order type)

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type STOP_MARKET \
  --quantity 0.001 \
  --stop-price 60000
```

---

### Example 5 — Debug logging

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001 \
  --log-level DEBUG
```

---

### Example 6 — Pass credentials on the command line

```bash
python cli.py \
  --symbol BTCUSDT \
  --side BUY \
  --type MARKET \
  --quantity 0.001 \
  --api-key YOUR_KEY \
  --api-secret YOUR_SECRET
```

---

## Logging

Logs are written to `logs/trading_bot.log` (auto-created).  
The file handler captures **DEBUG** and above; the console handler defaults to **INFO**.

Log entries contain:

- Timestamp
- Level
- Logger name (e.g. `trading_bot.client`, `trading_bot.orders`)
- Message (including full API request params and truncated response bodies)

The log file rotates at **5 MB** with 3 backup files.

---

## Validation & Error Handling

| Condition | Behaviour |
|-----------|-----------|
| Missing required flag | argparse exits with usage hint |
| Invalid symbol chars | Validation error, exit code 2 |
| Invalid side / type | Validation error, exit code 2 |
| Non-positive quantity | Validation error, exit code 2 |
| Missing price for LIMIT | Validation error, exit code 2 |
| Binance API error (e.g. -1121 Invalid symbol) | Prints error code + message, exit code 3 |
| Network timeout / connection refused | Exception logged, exit code 4 |

---

## Assumptions

1. **Testnet only** — the base URL is hard-coded to `https://testnet.binancefuture.com`. For production, change `BASE_URL` in `bot/client.py`.
2. **USDT-M perpetual futures** — all orders target the `/fapi/v1/order` endpoint (USDⓈ-M futures).
3. **Quantity precision** — the user is responsible for supplying a quantity that meets the symbol's `LOT_SIZE` filter. The bot does not auto-round; an exchange error is returned and logged if precision is wrong.
4. **`timeInForce` defaults to `GTC`** for LIMIT orders. This can be extended via a future `--tif` flag.
5. Credentials are loaded from `.env` via `python-dotenv`; they are **never logged**.

---

## Dependencies

```
requests>=2.31.0       # HTTP client for direct REST calls
python-dotenv>=1.0.0   # .env credential loading
```

No third-party Binance SDK is used — all API communication is via direct REST calls as permitted by the task specification.
