"""
Input validation for trading bot CLI parameters.
Validates symbol, side, order type, quantity, and price before any API call.
"""

from __future__ import annotations

from typing import Optional

from .logging_config import get_logger

logger = get_logger("validators")

VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_MARKET"}  # bonus: STOP_MARKET


def validate_symbol(symbol: str) -> str:
    """
    Validate and normalise a trading symbol.

    Args:
        symbol: Raw symbol string from user, e.g. 'btcusdt'.

    Returns:
        Upper-cased symbol string.

    Raises:
        ValueError: If symbol is empty or contains invalid characters.
    """
    symbol = symbol.strip().upper()
    if not symbol:
        raise ValueError("Symbol cannot be empty.")
    if not symbol.isalnum():
        raise ValueError(
            f"Symbol '{symbol}' contains invalid characters. Use alphanumeric only (e.g. BTCUSDT)."
        )
    logger.debug("Symbol validated: %s", symbol)
    return symbol


def validate_side(side: str) -> str:
    """
    Validate order side.

    Args:
        side: 'BUY' or 'SELL' (case-insensitive).

    Returns:
        Upper-cased side string.

    Raises:
        ValueError: If side is not BUY or SELL.
    """
    side = side.strip().upper()
    if side not in VALID_SIDES:
        raise ValueError(
            f"Invalid side '{side}'. Must be one of: {', '.join(sorted(VALID_SIDES))}."
        )
    logger.debug("Side validated: %s", side)
    return side


def validate_order_type(order_type: str) -> str:
    """
    Validate order type.

    Args:
        order_type: 'MARKET', 'LIMIT', or 'STOP_MARKET' (case-insensitive).

    Returns:
        Upper-cased order type string.

    Raises:
        ValueError: If order type is unsupported.
    """
    order_type = order_type.strip().upper()
    if order_type not in VALID_ORDER_TYPES:
        raise ValueError(
            f"Invalid order type '{order_type}'. Must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}."
        )
    logger.debug("Order type validated: %s", order_type)
    return order_type


def validate_quantity(quantity: str | float) -> float:
    """
    Validate order quantity.

    Args:
        quantity: Quantity as string or float.

    Returns:
        Positive float quantity.

    Raises:
        ValueError: If quantity is not a positive number.
    """
    try:
        qty = float(quantity)
    except (TypeError, ValueError):
        raise ValueError(f"Quantity '{quantity}' is not a valid number.")
    if qty <= 0:
        raise ValueError(f"Quantity must be greater than 0. Got: {qty}")
    logger.debug("Quantity validated: %s", qty)
    return qty


def validate_price(price: Optional[str | float], order_type: str) -> Optional[float]:
    """
    Validate price field based on order type.

    Args:
        price:      Price as string or float; may be None for MARKET orders.
        order_type: Already-validated order type string.

    Returns:
        Positive float price for LIMIT/STOP_MARKET, or None for MARKET.

    Raises:
        ValueError: If price is required but missing/invalid.
    """
    if order_type == "MARKET":
        if price is not None:
            logger.warning(
                "Price supplied for MARKET order — it will be ignored by the exchange."
            )
        return None

    # LIMIT and STOP_MARKET require a price
    if price is None:
        raise ValueError(f"Price is required for {order_type} orders.")
    try:
        p = float(price)
    except (TypeError, ValueError):
        raise ValueError(f"Price '{price}' is not a valid number.")
    if p <= 0:
        raise ValueError(f"Price must be greater than 0. Got: {p}")
    logger.debug("Price validated: %s", p)
    return p


def validate_stop_price(
    stop_price: Optional[str | float], order_type: str
) -> Optional[float]:
    """
    Validate stop_price for STOP_MARKET orders.

    Args:
        stop_price: Stop price value; may be None for non-stop orders.
        order_type: Already-validated order type string.

    Returns:
        Positive float stop price for STOP_MARKET, or None for other types.

    Raises:
        ValueError: If stop_price is required but missing/invalid.
    """
    if order_type != "STOP_MARKET":
        return None

    if stop_price is None:
        raise ValueError("stop_price is required for STOP_MARKET orders.")
    try:
        sp = float(stop_price)
    except (TypeError, ValueError):
        raise ValueError(f"stop_price '{stop_price}' is not a valid number.")
    if sp <= 0:
        raise ValueError(f"stop_price must be greater than 0. Got: {sp}")
    logger.debug("Stop price validated: %s", sp)
    return sp
