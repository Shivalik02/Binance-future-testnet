"""CLI input validation."""

import re
from decimal import Decimal, InvalidOperation

from trading_bot.bot.exceptions import ValidationError
from trading_bot.bot.orders import OrderRequest

SYMBOL_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")
VALID_SIDES = {"BUY", "SELL"}
VALID_ORDER_TYPES = {"MARKET", "LIMIT", "STOP_LIMIT"}
VALID_TIME_IN_FORCE = {"GTC", "IOC", "FOK"}


def _positive_decimal(value: str | None, field_name: str, *, required: bool = True) -> Decimal | None:
    if value is None:
        if required:
            raise ValidationError(f"{field_name} is required")
        return None

    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValidationError(f"{field_name} must be a valid number") from exc

    if not number.is_finite() or number <= 0:
        raise ValidationError(f"{field_name} must be greater than zero")
    return number


def validate_order(
    *,
    symbol: str,
    side: str,
    order_type: str,
    quantity: str,
    price: str | None = None,
    stop_price: str | None = None,
    time_in_force: str = "GTC",
) -> OrderRequest:
    """Normalize and validate raw order input."""
    normalized_symbol = symbol.strip().upper()
    normalized_side = side.strip().upper()
    normalized_type = order_type.strip().upper().replace("-", "_")
    normalized_tif = time_in_force.strip().upper()

    if not SYMBOL_PATTERN.fullmatch(normalized_symbol):
        raise ValidationError("symbol must contain 5-20 uppercase letters or digits, e.g. BTCUSDT")
    if normalized_side not in VALID_SIDES:
        raise ValidationError(f"side must be one of: {', '.join(sorted(VALID_SIDES))}")
    if normalized_type not in VALID_ORDER_TYPES:
        raise ValidationError(f"type must be one of: {', '.join(sorted(VALID_ORDER_TYPES))}")
    if normalized_tif not in VALID_TIME_IN_FORCE:
        raise ValidationError(f"time-in-force must be one of: {', '.join(sorted(VALID_TIME_IN_FORCE))}")

    validated_quantity = _positive_decimal(quantity, "quantity")
    requires_price = normalized_type in {"LIMIT", "STOP_LIMIT"}
    validated_price = _positive_decimal(price, "price", required=requires_price)
    validated_stop_price = _positive_decimal(
        stop_price,
        "stop-price",
        required=normalized_type == "STOP_LIMIT",
    )
    if validated_quantity is None:
        raise ValidationError("quantity is required")

    if normalized_type == "MARKET" and price is not None:
        raise ValidationError("price must not be provided for a MARKET order")
    if normalized_type != "STOP_LIMIT" and stop_price is not None:
        raise ValidationError("stop-price is only valid for a STOP_LIMIT order")

    return OrderRequest(
        symbol=normalized_symbol,
        side=normalized_side,
        order_type=normalized_type,
        quantity=validated_quantity,
        price=validated_price,
        stop_price=validated_stop_price,
        time_in_force=normalized_tif,
    )
