"""
trading_bot.bot — core package
"""
from .client import BinanceClient, BinanceClientError
from .logging_config import get_logger, setup_logging
from .orders import OrderManager, OrderResult
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

__all__ = [
    "BinanceClient",
    "BinanceClientError",
    "get_logger",
    "setup_logging",
    "OrderManager",
    "OrderResult",
    "validate_order_type",
    "validate_price",
    "validate_quantity",
    "validate_side",
    "validate_stop_price",
    "validate_symbol",
]
