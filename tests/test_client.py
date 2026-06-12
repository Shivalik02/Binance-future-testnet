import hashlib
import hmac
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

import requests

from trading_bot.bot.client import BinanceFuturesClient
from trading_bot.bot.exceptions import BinanceAPIError, NetworkError
from trading_bot.bot.validators import validate_order


class FakeResponse:
    def __init__(self, status_code: int, payload: object, reason: str = "") -> None:
        self.status_code = status_code
        self._payload = payload
        self.reason = reason
        self.text = str(payload)
        self.ok = 200 <= status_code < 300

    def json(self) -> object:
        return self._payload


class BinanceFuturesClientTests(unittest.TestCase):
    def setUp(self) -> None:
        self.session = Mock()
        self.client = BinanceFuturesClient(
            api_key="test-key",
            api_secret="test-secret",
            session=self.session,
            logger=Mock(),
        )
        self.order = validate_order(
            symbol="BTCUSDT",
            side="BUY",
            order_type="MARKET",
            quantity="0.001",
        )

    @patch("trading_bot.bot.client.time.time", return_value=1_700_000_000.0)
    def test_place_order_sends_signed_request(self, _mock_time: Mock) -> None:
        response_payload = {
            "orderId": 123,
            "status": "FILLED",
            "executedQty": "0.001",
            "avgPrice": "50000",
        }
        self.session.request.return_value = FakeResponse(200, response_payload)

        result = self.client.place_order(self.order)

        self.assertEqual(result, response_payload)
        request_kwargs = self.session.request.call_args.kwargs
        params = request_kwargs["params"]
        unsigned = {key: value for key, value in params.items() if key != "signature"}
        expected_signature = hmac.new(
            b"test-secret",
            urlencode(unsigned).encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        self.assertEqual(params["signature"], expected_signature)
        self.assertEqual(request_kwargs["headers"], {"X-MBX-APIKEY": "test-key"})
        self.assertEqual(request_kwargs["url"], "https://testnet.binancefuture.com/fapi/v1/order")

    def test_api_error_contains_binance_details(self) -> None:
        self.session.request.return_value = FakeResponse(
            400,
            {"code": -1121, "msg": "Invalid symbol."},
            "Bad Request",
        )

        with self.assertRaises(BinanceAPIError) as context:
            self.client.place_order(self.order)

        self.assertEqual(context.exception.status_code, 400)
        self.assertEqual(context.exception.error_code, -1121)

    def test_timeout_becomes_network_error(self) -> None:
        self.session.request.side_effect = requests.Timeout("late")

        with self.assertRaisesRegex(NetworkError, "timed out"):
            self.client.place_order(self.order)

    def test_stop_limit_uses_algo_order_endpoint(self) -> None:
        order = validate_order(
            symbol="BTCUSDT",
            side="SELL",
            order_type="STOP_LIMIT",
            quantity="0.001",
            price="90000",
            stop_price="90500",
        )
        self.session.request.return_value = FakeResponse(
            200,
            {"algoId": 456, "algoStatus": "NEW"},
        )

        self.client.place_order(order)

        request_kwargs = self.session.request.call_args.kwargs
        self.assertEqual(request_kwargs["url"], "https://testnet.binancefuture.com/fapi/v1/algoOrder")
        self.assertEqual(request_kwargs["params"]["triggerPrice"], "90500")


if __name__ == "__main__":
    unittest.main()
