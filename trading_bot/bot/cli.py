"""
CLI entry point for the Binance Futures Testnet trading bot.

Usage examples:
  # Market BUY
  python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL
  python -m bot.cli --symbol ETHUSDT --side SELL --type LIMIT --quantity 0.01 --price 3000

  # Stop-Market SELL
  python -m bot.cli --symbol BTCUSDT --side SELL --type STOP_MARKET --quantity 0.001 --stop-price 58000
"""

import argparse
import logging
import os
import sys

from dotenv import load_dotenv

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logging
from .orders import place_order, format_order_summary, format_order_response

# Initialise logging before anything else
logger = setup_logging()
_log = logging.getLogger("trading_bot.cli")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet — simple order placement CLI",
        formatter_class=argparse.RawTextHelpFormatter,
    )
    parser.add_argument(
        "--symbol",
        required=True,
        metavar="SYMBOL",
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        metavar="SIDE",
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        metavar="TYPE",
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        metavar="QTY",
        help="Order quantity (e.g. 0.001)",
    )
    parser.add_argument(
        "--price",
        default=None,
        metavar="PRICE",
        help="Limit price — required for LIMIT orders",
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        default=None,
        metavar="STOP_PRICE",
        help="Stop trigger price — required for STOP_MARKET orders",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        metavar="API_KEY",
        help="Binance Testnet API key (overrides .env / environment variable)",
    )
    parser.add_argument(
        "--api-secret",
        default=None,
        metavar="API_SECRET",
        help="Binance Testnet API secret (overrides .env / environment variable)",
    )
    return parser


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """
    Return (api_key, api_secret) from (in order of priority):
      1. CLI flags  --api-key / --api-secret
      2. Environment variables  BINANCE_API_KEY / BINANCE_API_SECRET
      3. .env file in the project root
    """
    load_dotenv()
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")
    if not api_key or not api_secret:
        print(
            "\n[ERROR] API credentials not found.\n"
            "  Provide them via:\n"
            "    • .env file  (BINANCE_API_KEY / BINANCE_API_SECRET)\n"
            "    • Environment variables\n"
            "    • CLI flags  --api-key / --api-secret\n",
            file=sys.stderr,
        )
        sys.exit(1)
    return api_key, api_secret


def main(argv: list[str] | None = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    _log.info(
        "CLI invoked — symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
        args.symbol,
        args.side,
        args.order_type,
        args.quantity,
        args.price,
        args.stop_price,
    )

    # ── Print order summary ──────────────────────────────────────────────
    print(
        format_order_summary(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    )

    # ── Resolve credentials ──────────────────────────────────────────────
    api_key, api_secret = resolve_credentials(args)

    # ── Build client ─────────────────────────────────────────────────────
    client = BinanceClient(api_key=api_key, api_secret=api_secret)

    # ── Place order ──────────────────────────────────────────────────────
    try:
        response = place_order(
            client=client,
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
        )
    except ValueError as exc:
        print(f"\n[VALIDATION ERROR] {exc}", file=sys.stderr)
        _log.error("Validation error: %s", exc)
        sys.exit(2)
    except BinanceAPIError as exc:
        print(f"\n[API ERROR] {exc}", file=sys.stderr)
        _log.error("BinanceAPIError: code=%s msg=%s", exc.code, exc.message)
        sys.exit(3)
    except Exception as exc:
        print(f"\n[NETWORK/UNEXPECTED ERROR] {exc}", file=sys.stderr)
        _log.exception("Unexpected error during order placement: %s", exc)
        sys.exit(4)

    # ── Print response ───────────────────────────────────────────────────
    print(format_order_response(response))
    print("\n  ✅  Order placed successfully!\n")
    _log.info("Order completed successfully — orderId=%s", response.get("orderId"))


if __name__ == "__main__":
    main()
