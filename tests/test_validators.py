import unittest

from trading_bot.bot.exceptions import ValidationError
from trading_bot.bot.validators import validate_order


class ValidateOrderTests(unittest.TestCase):
    def test_normalizes_valid_market_order(self) -> None:
        order = validate_order(
            symbol="btcusdt",
            side="buy",
            order_type="market",
            quantity="0.001",
        )

        self.assertEqual(order.symbol, "BTCUSDT")
        self.assertEqual(order.side, "BUY")
        self.assertEqual(order.to_api_params()["quantity"], "0.001")
        self.assertNotIn("price", order.to_api_params())

    def test_limit_requires_price(self) -> None:
        with self.assertRaisesRegex(ValidationError, "price is required"):
            validate_order(
                symbol="BTCUSDT",
                side="SELL",
                order_type="LIMIT",
                quantity="0.001",
            )

    def test_market_rejects_price(self) -> None:
        with self.assertRaisesRegex(ValidationError, "must not be provided"):
            validate_order(
                symbol="BTCUSDT",
                side="BUY",
                order_type="MARKET",
                quantity="0.001",
                price="100",
            )

    def test_stop_limit_maps_to_binance_stop(self) -> None:
        order = validate_order(
            symbol="BTCUSDT",
            side="SELL",
            order_type="stop-limit",
            quantity="0.001",
            price="90000",
            stop_price="90500",
        )

        params = order.to_api_params()
        self.assertEqual(params["type"], "STOP")
        self.assertEqual(params["algoType"], "CONDITIONAL")
        self.assertEqual(params["triggerPrice"], "90500")
        self.assertEqual(params["timeInForce"], "GTC")
        self.assertEqual(order.api_path, "/fapi/v1/algoOrder")

    def test_rejects_non_positive_quantity(self) -> None:
        with self.assertRaisesRegex(ValidationError, "greater than zero"):
            validate_order(
                symbol="BTCUSDT",
                side="BUY",
                order_type="MARKET",
                quantity="0",
            )


if __name__ == "__main__":
    unittest.main()
