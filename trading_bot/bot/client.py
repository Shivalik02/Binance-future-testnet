"""Minimal signed REST client for Binance USD-M Futures."""

import hashlib
import hmac
import logging
import time
from typing import Any
from urllib.parse import urlencode

import requests

from trading_bot.bot.exceptions import BinanceAPIError, ConfigurationError, NetworkError
from trading_bot.bot.orders import OrderRequest

DEFAULT_BASE_URL = "https://testnet.binancefuture.com"


class BinanceFuturesClient:
    """Small wrapper around Binance Futures signed order endpoints."""

    def __init__(
        self,
        *,
        api_key: str,
        api_secret: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: float = 10.0,
        recv_window: int = 5000,
        session: requests.Session | None = None,
        logger: logging.Logger | None = None,
    ) -> None:
        if not api_key or not api_secret:
            raise ConfigurationError("BINANCE_API_KEY and BINANCE_API_SECRET are required")
        if not base_url.lower().startswith("https://"):
            raise ConfigurationError("base URL must use HTTPS")
        if timeout <= 0:
            raise ConfigurationError("timeout must be greater than zero")

        self.api_key = api_key
        self.api_secret = api_secret
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window
        self.session = session or requests.Session()
        self.logger = logger or logging.getLogger("trading_bot")

    def _signature(self, query_string: str) -> str:
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _safe_payload(payload: dict[str, Any]) -> dict[str, Any]:
        return {key: value for key, value in payload.items() if key != "signature"}

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, Any] | None = None,
        signed: bool = False,
    ) -> dict[str, Any]:
        payload = dict(params or {})
        if signed:
            payload["recvWindow"] = self.recv_window
            payload["timestamp"] = int(time.time() * 1000)
            payload["signature"] = self._signature(urlencode(payload))

        url = f"{self.base_url}{path}"
        self.logger.info(
            "API request | method=%s | url=%s | params=%s",
            method.upper(),
            url,
            self._safe_payload(payload),
        )

        try:
            response = self.session.request(
                method=method,
                url=url,
                params=payload,
                headers={"X-MBX-APIKEY": self.api_key},
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            self.logger.exception("API request timed out | method=%s | url=%s", method.upper(), url)
            raise NetworkError(f"request to Binance timed out after {self.timeout:g} seconds") from exc
        except requests.RequestException as exc:
            self.logger.exception("API network failure | method=%s | url=%s", method.upper(), url)
            raise NetworkError(f"could not reach Binance: {exc}") from exc

        try:
            data = response.json()
        except ValueError as exc:
            self.logger.error(
                "API returned invalid JSON | status=%s | body=%r",
                response.status_code,
                response.text[:500],
            )
            raise BinanceAPIError(
                "Binance returned an invalid JSON response",
                status_code=response.status_code,
            ) from exc

        self.logger.info("API response | status=%s | body=%s", response.status_code, data)

        if not response.ok:
            message = data.get("msg", response.reason) if isinstance(data, dict) else response.reason
            code = data.get("code") if isinstance(data, dict) else None
            unknown = response.status_code == 503 and "unknown error" in str(message).lower()
            error = BinanceAPIError(
                str(message),
                status_code=response.status_code,
                error_code=code,
                execution_status_unknown=unknown,
            )
            self.logger.error("API error | %s", error)
            raise error

        if not isinstance(data, dict):
            raise BinanceAPIError("Binance returned an unexpected response format")
        return data

    def place_order(self, order: OrderRequest) -> dict[str, Any]:
        """Place one validated USD-M Futures order."""
        return self._request("POST", order.api_path, params=order.to_api_params(), signed=True)
