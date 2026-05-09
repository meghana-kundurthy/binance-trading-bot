"""
Order placement orchestration layer.
Bridges validation → client → formatted output, keeping CLI and client decoupled.
"""

import logging
from decimal import Decimal

from .client import BinanceClient, BinanceAPIError
from .validators import (
    validate_symbol,
    validate_side,
    validate_order_type,
    validate_quantity,
    validate_price,
    validate_stop_price,
)

_log = logging.getLogger("trading_bot.orders")


def place_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
) -> dict:
    """
    Validate all inputs and place an order via the Binance client.

    Returns the raw order response dict from Binance.
    Raises ValueError on bad input, BinanceAPIError on API failures.
    """
    # --- validate ---
    symbol = validate_symbol(symbol)
    side = validate_side(side)
    order_type = validate_order_type(order_type)
    qty: Decimal = validate_quantity(quantity)
    prc: Decimal | None = validate_price(price, order_type)
    stp: Decimal | None = validate_stop_price(stop_price, order_type)

    _log.info(
        "Order request validated — symbol=%s side=%s type=%s qty=%s price=%s stopPrice=%s",
        symbol,
        side,
        order_type,
        qty,
        prc,
        stp,
    )

    # --- place ---
    response = client.place_order(
        symbol=symbol,
        side=side,
        order_type=order_type,
        quantity=qty,
        price=prc,
        stop_price=stp,
    )
    return response


def format_order_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None,
    stop_price: str | None,
) -> str:
    """Return a human-readable summary of the intended order."""
    lines = [
        "─" * 46,
        "  ORDER REQUEST SUMMARY",
        "─" * 46,
        f"  Symbol     : {symbol.upper()}",
        f"  Side       : {side.upper()}",
        f"  Type       : {order_type.upper()}",
        f"  Quantity   : {quantity}",
    ]
    if price:
        lines.append(f"  Price      : {price}")
    if stop_price:
        lines.append(f"  Stop Price : {stop_price}")
    lines.append("─" * 46)
    return "\n".join(lines)


def format_order_response(response: dict) -> str:
    """Return a human-readable summary of the Binance order response."""
    lines = [
        "─" * 46,
        "  ORDER RESPONSE",
        "─" * 46,
        f"  Order ID   : {response.get('orderId', 'N/A')}",
        f"  Status     : {response.get('status', 'N/A')}",
        f"  Symbol     : {response.get('symbol', 'N/A')}",
        f"  Side       : {response.get('side', 'N/A')}",
        f"  Type       : {response.get('type', 'N/A')}",
        f"  Orig Qty   : {response.get('origQty', 'N/A')}",
        f"  Exec Qty   : {response.get('executedQty', 'N/A')}",
        f"  Avg Price  : {response.get('avgPrice', 'N/A')}",
        f"  Price      : {response.get('price', 'N/A')}",
        f"  Time       : {response.get('updateTime', 'N/A')}",
        "─" * 46,
    ]
    return "\n".join(lines)
