"""Order request model and Binance parameter conversion."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class OrderRequest:
    """A validated order request."""

    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal | None = None
    stop_price: Decimal | None = None
    time_in_force: str = "GTC"

    @staticmethod
    def _decimal_text(value: Decimal) -> str:
        return format(value, "f")

    @classmethod
    def _required_decimal_text(cls, value: Decimal | None, field_name: str) -> str:
        if value is None:
            raise ValueError(f"{field_name} is required for {field_name}-based orders")
        return cls._decimal_text(value)

    def to_api_params(self) -> dict[str, str]:
        """Convert the request into Binance USD-M Futures API parameters."""
        api_type = "STOP" if self.order_type == "STOP_LIMIT" else self.order_type
        params = {
            "symbol": self.symbol,
            "side": self.side,
            "type": api_type,
            "quantity": self._decimal_text(self.quantity),
            "newOrderRespType": "RESULT",
        }

        if self.order_type in {"LIMIT", "STOP_LIMIT"}:
            params["price"] = self._required_decimal_text(self.price, "price")
            params["timeInForce"] = self.time_in_force

        if self.order_type == "STOP_LIMIT":
            params["algoType"] = "CONDITIONAL"
            params["triggerPrice"] = self._required_decimal_text(self.stop_price, "stop price")

        return params

    @property
    def api_path(self) -> str:
        """Return the Binance endpoint required for this order type."""
        return "/fapi/v1/algoOrder" if self.order_type == "STOP_LIMIT" else "/fapi/v1/order"

    def summary(self) -> dict[str, str]:
        """Return user-facing order fields."""
        fields = {
            "symbol": self.symbol,
            "side": self.side,
            "type": self.order_type,
            "quantity": self._decimal_text(self.quantity),
        }
        if self.price is not None:
            fields["price"] = self._decimal_text(self.price)
        if self.stop_price is not None:
            fields["stopPrice"] = self._decimal_text(self.stop_price)
        if self.order_type in {"LIMIT", "STOP_LIMIT"}:
            fields["timeInForce"] = self.time_in_force
        return fields
