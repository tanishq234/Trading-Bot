#!/usr/bin/env python3
"""
cli.py — Command-line entry point for the Binance Futures Trading Bot.

Usage examples
--------------
# Market BUY
python cli.py --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# Limit SELL
python cli.py --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# Stop-Market BUY (bonus)
python cli.py --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 60000

# Override log level
python cli.py --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01 --log-level DEBUG
"""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv

from bot.client import BinanceClient, BinanceClientError
from bot.logging_config import get_logger, setup_logging
from bot.orders import OrderManager
from bot.validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

# Load .env file if present (API_KEY / API_SECRET)
load_dotenv()


def build_parser() -> argparse.ArgumentParser:
    """Construct and return the argument parser."""
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Binance Futures Testnet trading bot — place MARKET, LIMIT, and STOP_MARKET orders.",
        formatter_class=argparse.RawTextHelpFormatter,
    )

    parser.add_argument(
        "--symbol",
        required=True,
        help="Trading pair symbol, e.g. BTCUSDT",
    )
    parser.add_argument(
        "--side",
        required=True,
        choices=["BUY", "SELL"],
        type=str.upper,
        help="Order side: BUY or SELL",
    )
    parser.add_argument(
        "--type",
        dest="order_type",
        required=True,
        choices=["MARKET", "LIMIT", "STOP_MARKET"],
        type=str.upper,
        help="Order type: MARKET | LIMIT | STOP_MARKET",
    )
    parser.add_argument(
        "--quantity",
        required=True,
        type=float,
        help="Order quantity in base asset units (e.g. 0.001 BTC)",
    )
    parser.add_argument(
        "--price",
        type=float,
        default=None,
        help="Limit price (required for LIMIT orders)",
    )
    parser.add_argument(
        "--stop-price",
        dest="stop_price",
        type=float,
        default=None,
        help="Stop trigger price (required for STOP_MARKET orders)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Binance API key (overrides BINANCE_API_KEY env var)",
    )
    parser.add_argument(
        "--api-secret",
        default=None,
        help="Binance API secret (overrides BINANCE_API_SECRET env var)",
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        type=str.upper,
        help="Console log verbosity (default: INFO)",
    )

    return parser


def resolve_credentials(args: argparse.Namespace) -> tuple[str, str]:
    """
    Resolve API credentials from CLI args or environment variables.

    Priority: CLI flag > .env / environment variable.

    Returns:
        Tuple of (api_key, api_secret).

    Raises:
        SystemExit: If credentials are not found.
    """
    api_key = args.api_key or os.getenv("BINANCE_API_KEY", "")
    api_secret = args.api_secret or os.getenv("BINANCE_API_SECRET", "")

    if not api_key or not api_secret:
        print(
            "\n[ERROR] API credentials not found.\n"
            "  Set BINANCE_API_KEY and BINANCE_API_SECRET in a .env file,\n"
            "  or pass --api-key / --api-secret on the command line.\n",
            file=sys.stderr,
        )
        sys.exit(1)

    return api_key, api_secret


def validate_cli_args(args: argparse.Namespace, logger) -> dict:
    """
    Run all validators on parsed CLI arguments.

    Returns:
        Dict of validated parameters ready for OrderManager.

    Raises:
        SystemExit: On any validation failure.
    """
    params: dict = {}
    errors: list[str] = []

    try:
        params["symbol"] = validate_symbol(args.symbol)
    except ValueError as exc:
        errors.append(str(exc))

    try:
        params["side"] = validate_side(args.side)
    except ValueError as exc:
        errors.append(str(exc))

    try:
        params["order_type"] = validate_order_type(args.order_type)
    except ValueError as exc:
        errors.append(str(exc))

    try:
        params["quantity"] = validate_quantity(args.quantity)
    except ValueError as exc:
        errors.append(str(exc))

    # Only validate price / stop_price once order_type is confirmed
    order_type = params.get("order_type", args.order_type.upper())

    try:
        params["price"] = validate_price(args.price, order_type)
    except ValueError as exc:
        errors.append(str(exc))

    try:
        params["stop_price"] = validate_stop_price(args.stop_price, order_type)
    except ValueError as exc:
        errors.append(str(exc))

    if errors:
        for err in errors:
            logger.error("Validation error: %s", err)
            print(f"[VALIDATION ERROR] {err}", file=sys.stderr)
        sys.exit(2)

    return params


def main() -> None:
    """Main CLI entry point."""
    parser = build_parser()
    args = parser.parse_args()

    # Setup logging first so everything after is captured
    logger = setup_logging(args.log_level)
    log = get_logger("cli")

    log.info("=" * 60)
    log.info("Trading Bot started")
    log.info("Args: %s", vars(args))

    # 1. Resolve credentials
    api_key, api_secret = resolve_credentials(args)

    # 2. Validate all inputs
    params = validate_cli_args(args, log)

    # 3. Build client + order manager
    try:
        client = BinanceClient(api_key=api_key, api_secret=api_secret)
        manager = OrderManager(client)
    except ValueError as exc:
        log.error("Failed to initialise client: %s", exc)
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    # 4. Place the order
    try:
        result = manager.place_order(
            symbol=params["symbol"],
            side=params["side"],
            order_type=params["order_type"],
            quantity=params["quantity"],
            price=params.get("price"),
            stop_price=params.get("stop_price"),
        )
        print(result.summary())
        print("\n✅  Order placed successfully!\n")
        log.info("Order placed successfully: orderId=%s", result.order_id)

    except BinanceClientError as exc:
        log.error("Binance API error: code=%s msg=%s", exc.code, exc.message)
        print(f"\n❌  Binance API Error [{exc.code}]: {exc.message}\n", file=sys.stderr)
        sys.exit(3)

    except ValueError as exc:
        log.error("Order parameter error: %s", exc)
        print(f"\n❌  Invalid parameter: {exc}\n", file=sys.stderr)
        sys.exit(2)

    except Exception as exc:
        log.exception("Unexpected error: %s", exc)
        print(f"\n❌  Unexpected error: {exc}\n", file=sys.stderr)
        sys.exit(4)

    finally:
        log.info("Trading Bot session ended")
        log.info("=" * 60)


if __name__ == "__main__":
    main()
