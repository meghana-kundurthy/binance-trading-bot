# Binance Futures Testnet — Trading Bot

A clean, production-style Python CLI application that places **MARKET**, **LIMIT**, and **STOP_MARKET** orders on the Binance Futures Testnet (USDT-M).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py          # Package exports
│   ├── client.py            # Binance REST API wrapper (auth, signing, requests)
│   ├── orders.py            # Order orchestration + output formatting
│   ├── validators.py        # Input validation (raises ValueError on bad input)
│   ├── logging_config.py    # Rotating file + console logging setup
│   └── cli.py               # argparse CLI entry point
├── logs/
│   └── trading_bot.log      # Auto-created on first run
├── .env.example             # Template for API credentials
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Register on Binance Futures Testnet

1. Visit [https://testnet.binancefuture.com](https://testnet.binancefuture.com)
2. Sign up / log in and navigate to **API Management**
3. Generate a new API key + secret and copy them

### 2. Clone / extract the project

```bash
cd trading_bot
```

### 3. Create a virtual environment & install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configure credentials

```bash
cp .env.example .env
```

Edit `.env`:

```env
BINANCE_API_KEY=your_testnet_api_key_here
BINANCE_API_SECRET=your_testnet_api_secret_here
```

> ⚠️ **Never commit `.env` to version control.** It is already listed in `.gitignore`.

---

## Running the Bot

All commands use `python -m bot.cli` from the project root (with the virtual environment active).

### Market BUY

```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

### Market SELL

```bash
python -m bot.cli --symbol BTCUSDT --side SELL --type MARKET --quantity 0.001
```

### Limit SELL

```bash
python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000
```

### Limit BUY

```bash
python -m bot.cli --symbol BTCUSDT --side BUY --type LIMIT --quantity 0.001 --price 55000
```

### Stop-Market SELL (bonus order type)

```bash
python -m bot.cli --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 58000
```

### Passing credentials via CLI flags (no .env required)

```bash
python -m bot.cli \
  --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001 \
  --api-key YOUR_KEY --api-secret YOUR_SECRET
```

---

## Example Terminal Output

```
──────────────────────────────────────────────
  ORDER REQUEST SUMMARY
──────────────────────────────────────────────
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Quantity   : 0.001
──────────────────────────────────────────────
──────────────────────────────────────────────
  ORDER RESPONSE
──────────────────────────────────────────────
  Order ID   : 4381729
  Status     : FILLED
  Symbol     : BTCUSDT
  Side       : BUY
  Type       : MARKET
  Orig Qty   : 0.001
  Exec Qty   : 0.001
  Avg Price  : 57843.20000
  Price      : 0
  Time       : 1720599122015
──────────────────────────────────────────────

  ✅  Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot.log` automatically.

| Level   | Destination      | Content                                      |
|---------|------------------|----------------------------------------------|
| DEBUG   | File only        | Full request params, raw API responses       |
| INFO    | File only        | Validated inputs, placed order details       |
| WARNING | File + console   | Validation errors caught before API call     |
| ERROR   | File + console   | API errors, network failures, unexpected errors |

The log file rotates at **5 MB** and keeps **3 backups**.

---

## CLI Reference

```
usage: trading_bot [-h] --symbol SYMBOL --side SIDE --type TYPE
                   --quantity QTY [--price PRICE]
                   [--stop-price STOP_PRICE]
                   [--api-key API_KEY] [--api-secret API_SECRET]

Options:
  --symbol      Trading pair (e.g. BTCUSDT)
  --side        BUY or SELL
  --type        MARKET | LIMIT | STOP_MARKET
  --quantity    Order quantity (e.g. 0.001)
  --price       Limit price — required for LIMIT orders
  --stop-price  Trigger price — required for STOP_MARKET orders
  --api-key     Overrides .env / env var BINANCE_API_KEY
  --api-secret  Overrides .env / env var BINANCE_API_SECRET
```

---

## Error Handling

| Scenario                  | Exit code | Behaviour                              |
|---------------------------|-----------|----------------------------------------|
| Invalid input             | 2         | Prints `[VALIDATION ERROR]` message    |
| Binance API error         | 3         | Prints `[API ERROR]` with code + msg  |
| Network / unexpected error| 4         | Prints `[NETWORK/UNEXPECTED ERROR]`   |

---

## Assumptions

1. **Testnet only** — the base URL is hardcoded to `https://testnet.binancefuture.com`. Do not use real credentials.
2. **USDT-M futures** — all pairs must end in `USDT` (e.g. `BTCUSDT`, `ETHUSDT`).
3. **Hedge mode not supported** — orders default to `positionSide=BOTH` (one-way mode). Enable one-way mode in testnet account settings if you encounter errors.
4. **No `python-binance` dependency** — uses raw `requests` for full transparency.
5. **Quantity precision** — Binance enforces per-symbol lot size rules. If you receive a `-1111` error, adjust your quantity to match the symbol's step size (e.g. BTC: 0.001 minimum).

---

## Dependencies

```
requests>=2.31.0
python-dotenv>=1.0.0
```

---

## Author

Built as part of the Primetrade.ai Python Developer Intern application task.
