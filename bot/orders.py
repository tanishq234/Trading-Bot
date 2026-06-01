"""
Order placement logic for Binance Futures Testnet.
Wraps the BinanceClient to build correctly-typed order payloads
and return normalised result objects.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, Optional

from .client import BinanceClient
from .logging_config import get_logger
from .validators import (
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_stop_price,
    validate_symbol,
)

logger = get_logger("orders")


@dataclass
class OrderResult:
    """Normalised representation of a Binance order response."""

    order_id: int
    symbol: str
    side: str
    order_type: str
    status: str
    orig_qty: str
    executed_qty: str
    avg_price: str
    price: str
    raw: Dict[str, Any] = field(repr=False)

    def summary(self) -> str:
        """Return a human-readable order summary string."""
        lines = [
            "─" * 52,
            "  ORDER RESULT",
            "─" * 52,
            f"  Order ID    : {self.order_id}",
            f"  Symbol      : {self.symbol}",
            f"  Side        : {self.side}",
            f"  Type        : {self.order_type}",
            f"  Status      : {self.status}",
            f"  Orig Qty    : {self.orig_qty}",
            f"  Executed Qty: {self.executed_qty}",
            f"  Avg Price   : {self.avg_price}",
            f"  Price       : {self.price}",
            "─" * 52,
        ]
        return "\n".join(lines)


def _parse_response(raw: Dict[str, Any]) -> OrderResult:
    """Convert raw Binance API response dict to an OrderResult."""
    return OrderResult(
        order_id=raw.get("orderId", 0),
        symbol=raw.get("symbol", ""),
        side=raw.get("side", ""),
        order_type=raw.get("type", ""),
        status=raw.get("status", ""),
        orig_qty=raw.get("origQty", "0"),
        executed_qty=raw.get("executedQty", "0"),
        avg_price=raw.get("avgPrice", "0"),
        price=raw.get("price", "0"),
        raw=raw,
    )


class OrderManager:
    """
    High-level order management layer.

    Validates inputs, builds the correct API payload,
    delegates to BinanceClient, and returns OrderResult objects.
    """

    def __init__(self, client: BinanceClient) -> None:
        self.client = client

    # ------------------------------------------------------------------
    # Core order methods
    # ------------------------------------------------------------------

    def place_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float | str,
    ) -> OrderResult:
        """
        Place a MARKET order.

        Args:
            symbol:   Trading pair, e.g. 'BTCUSDT'.
            side:     'BUY' or 'SELL'.
            quantity: Order size in base asset units.

        Returns:
            OrderResult with exchange response data.
        """
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        qty = validate_quantity(quantity)

        payload: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "MARKET",
            "quantity": qty,
        }

        logger.info(
            "MARKET order request → symbol=%s side=%s qty=%s", symbol, side, qty
        )
        self._print_request_summary("MARKET", symbol, side, qty)

        raw = self.client.place_order(**payload)
        result = _parse_response(raw)
        logger.info("MARKET order success → orderId=%s status=%s", result.order_id, result.status)
        return result

    def place_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: float | str,
        price: float | str,
        time_in_force: str = "GTC",
    ) -> OrderResult:
        """
        Place a LIMIT order.

        Args:
            symbol:        Trading pair.
            side:          'BUY' or 'SELL'.
            quantity:      Order size in base asset units.
            price:         Limit price.
            time_in_force: GTC / IOC / FOK (default GTC).

        Returns:
            OrderResult with exchange response data.
        """
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        qty = validate_quantity(quantity)
        p = validate_price(price, "LIMIT")

        payload: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "LIMIT",
            "quantity": qty,
            "price": p,
            "timeInForce": time_in_force,
        }

        logger.info(
            "LIMIT order request → symbol=%s side=%s qty=%s price=%s tif=%s",
            symbol, side, qty, p, time_in_force,
        )
        self._print_request_summary("LIMIT", symbol, side, qty, price=p)

        raw = self.client.place_order(**payload)
        result = _parse_response(raw)
        logger.info("LIMIT order success → orderId=%s status=%s", result.order_id, result.status)
        return result

    def place_stop_market_order(
        self,
        symbol: str,
        side: str,
        quantity: float | str,
        stop_price: float | str,
    ) -> OrderResult:
        """
        Place a STOP_MARKET order (bonus order type).

        Args:
            symbol:     Trading pair.
            side:       'BUY' or 'SELL'.
            quantity:   Order size in base asset units.
            stop_price: Trigger price for the stop.

        Returns:
            OrderResult with exchange response data.
        """
        symbol = validate_symbol(symbol)
        side = validate_side(side)
        qty = validate_quantity(quantity)
        sp = validate_stop_price(stop_price, "STOP_MARKET")

        payload: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": "STOP_MARKET",
            "quantity": qty,
            "stopPrice": sp,
        }

        logger.info(
            "STOP_MARKET order request → symbol=%s side=%s qty=%s stopPrice=%s",
            symbol, side, qty, sp,
        )
        self._print_request_summary("STOP_MARKET", symbol, side, qty, stop_price=sp)

        raw = self.client.place_order(**payload)
        result = _parse_response(raw)
        logger.info(
            "STOP_MARKET order success → orderId=%s status=%s", result.order_id, result.status
        )
        return result

    # ------------------------------------------------------------------
    # Unified entry point (dispatches by order_type)
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float | str,
        price: Optional[float | str] = None,
        stop_price: Optional[float | str] = None,
    ) -> OrderResult:
        """
        Unified order placement dispatcher.

        Validates order_type and routes to the appropriate method.
        """
        order_type = validate_order_type(order_type)

        if order_type == "MARKET":
            return self.place_market_order(symbol, side, quantity)
        elif order_type == "LIMIT":
            if price is None:
                raise ValueError("Price is required for LIMIT orders.")
            return self.place_limit_order(symbol, side, quantity, price)
        elif order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stop_price is required for STOP_MARKET orders.")
            return self.place_stop_market_order(symbol, side, quantity, stop_price)
        else:
            raise ValueError(f"Unsupported order type: {order_type}")

    # ------------------------------------------------------------------
    # Helper
    # ------------------------------------------------------------------

    @staticmethod
    def _print_request_summary(
        order_type: str,
        symbol: str,
        side: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ) -> None:
        """Print a formatted order request summary to stdout."""
        lines = [
            "",
            "─" * 52,
            "  ORDER REQUEST SUMMARY",
            "─" * 52,
            f"  Type     : {order_type}",
            f"  Symbol   : {symbol}",
            f"  Side     : {side}",
            f"  Quantity : {quantity}",
        ]
        if price is not None:
            lines.append(f"  Price    : {price}")
        if stop_price is not None:
            lines.append(f"  StopPrice: {stop_price}")
        lines.append("─" * 52)
        print("\n".join(lines))
