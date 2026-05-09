"""
Binance Futures Testnet REST API client wrapper.
Handles authentication (HMAC-SHA256 signature), request construction,
logging of every request/response, and structured error handling.
"""

import hashlib
import hmac
import logging
import time
import urllib.parse
from decimal import Decimal
from typing import Any

import requests

from .logging_config import setup_logging

BASE_URL = "https://testnet.binancefuture.com"

logger = setup_logging()
_log = logging.getLogger("trading_bot.client")


class BinanceAPIError(Exception):
    """Raised when the Binance API returns an error response."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"Binance API error {code}: {message}")


class BinanceClient:
    """
    Thin wrapper around the Binance Futures Testnet REST API.

    Parameters
    ----------
    api_key:    Testnet API key
    api_secret: Testnet API secret
    timeout:    HTTP request timeout in seconds (default 10)
    """

    def __init__(self, api_key: str, api_secret: str, timeout: int = 10):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self._api_key = api_key
        self._api_secret = api_secret
        self._timeout = timeout
        self._session = requests.Session()
        self._session.headers.update({"X-MBX-APIKEY": self._api_key})
        _log.info("BinanceClient initialised — base URL: %s", BASE_URL)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _sign(self, params: dict) -> dict:
        """Append a server timestamp and HMAC-SHA256 signature to params."""
        params["timestamp"] = int(time.time() * 1000)
        query = urllib.parse.urlencode(params)
        signature = hmac.new(
            self._api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        params["signature"] = signature
        return params

    def _request(
        self,
        method: str,
        endpoint: str,
        params: dict | None = None,
        signed: bool = False,
    ) -> Any:
        """
        Execute an HTTP request, log it, and return parsed JSON.
        Raises BinanceAPIError on non-2xx Binance responses.
        Raises requests.RequestException on network failures.
        """
        url = BASE_URL + endpoint
        params = params or {}
        if signed:
            params = self._sign(params)

        _log.debug("REQUEST  %s %s  params=%s", method.upper(), url, params)

        try:
            response = self._session.request(
                method,
                url,
                params=params,
                timeout=self._timeout,
            )
        except requests.ConnectionError as exc:
            _log.error("Network connection error: %s", exc)
            raise
        except requests.Timeout as exc:
            _log.error("Request timed out after %ss: %s", self._timeout, exc)
            raise

        _log.debug(
            "RESPONSE %s %s  status=%s  body=%s",
            method.upper(),
            url,
            response.status_code,
            response.text[:2000],  # truncate very large payloads in log
        )

        try:
            data = response.json()
        except ValueError:
            _log.error("Could not parse JSON response: %s", response.text[:500])
            response.raise_for_status()
            return {}

        # Binance signals errors in HTTP 4xx/5xx or via {"code": <negative>, "msg": "..."}
        if isinstance(data, dict) and data.get("code", 0) < 0:
            raise BinanceAPIError(data["code"], data.get("msg", "Unknown error"))

        if not response.ok:
            _log.error("HTTP error %s: %s", response.status_code, response.text[:500])
            response.raise_for_status()

        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_server_time(self) -> int:
        """Return Binance server time in milliseconds."""
        data = self._request("GET", "/fapi/v1/time")
        return data["serverTime"]

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Decimal | None = None,
        stop_price: Decimal | None = None,
        time_in_force: str = "GTC",
    ) -> dict:
        """
        Place a futures order.

        Parameters
        ----------
        symbol        : e.g. "BTCUSDT"
        side          : "BUY" or "SELL"
        order_type    : "MARKET", "LIMIT", or "STOP_MARKET"
        quantity      : order quantity
        price         : required for LIMIT orders
        stop_price    : required for STOP_MARKET orders
        time_in_force : "GTC" (default) | "IOC" | "FOK"  — LIMIT only
        """
        params: dict = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": str(quantity),
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("price is required for LIMIT orders.")
            params["price"] = str(price)
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stopPrice is required for STOP_MARKET orders.")
            params["stopPrice"] = str(stop_price)

        _log.info(
            "Placing %s %s order — symbol=%s qty=%s price=%s stopPrice=%s",
            side,
            order_type,
            symbol,
            quantity,
            price,
            stop_price,
        )

        result = self._request("POST", "/fapi/v1/order", params=params, signed=True)

        _log.info(
            "Order placed — orderId=%s status=%s executedQty=%s avgPrice=%s",
            result.get("orderId"),
            result.get("status"),
            result.get("executedQty"),
            result.get("avgPrice"),
        )
        return result
