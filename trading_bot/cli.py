"""Command-line interface for placing Binance Futures Testnet orders."""

import argparse
import os
import sys
from typing import Any, Sequence

from trading_bot.bot.client import DEFAULT_BASE_URL, BinanceFuturesClient
from trading_bot.bot.exceptions import TradingBotError
from trading_bot.bot.logging_config import close_logging, configure_logging
from trading_bot.bot.orders import OrderRequest
from trading_bot.bot.validators import validate_order


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading-bot",
        description="Place MARKET, LIMIT, or STOP_LIMIT orders on Binance USD-M Futures Testnet.",
    )
    parser.add_argument("--symbol", required=True, help="Trading symbol, e.g. BTCUSDT")
    parser.add_argument("--side", required=True, help="BUY or SELL")
    parser.add_argument("--type", dest="order_type", required=True, help="MARKET, LIMIT, or STOP_LIMIT")
    parser.add_argument("--quantity", required=True, help="Positive order quantity")
    parser.add_argument("--price", help="Positive limit price; required for LIMIT and STOP_LIMIT")
    parser.add_argument("--stop-price", help="Positive trigger price; required for STOP_LIMIT")
    parser.add_argument("--time-in-force", default="GTC", help="GTC, IOC, or FOK (default: GTC)")
    parser.add_argument(
        "--log-file",
        default=os.getenv("TRADING_BOT_LOG_FILE", "logs/trading_bot.log"),
        help="Log file path (default: logs/trading_bot.log)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and print the request without sending it to Binance",
    )
    return parser


def _print_fields(title: str, fields: dict[str, Any]) -> None:
    print(title)
    for name, value in fields.items():
        print(f"  {name}: {value if value not in (None, '') else 'N/A'}")


def _response_summary(response: dict[str, Any]) -> dict[str, Any]:
    summary = {
        "status": response.get("status") or response.get("algoStatus"),
        "symbol": response.get("symbol"),
        "side": response.get("side"),
        "type": response.get("type") or response.get("orderType"),
        "executedQty": response.get("executedQty"),
        "avgPrice": response.get("avgPrice"),
    }
    identifier = (
        {"algoId": response.get("algoId")}
        if "algoId" in response
        else {"orderId": response.get("orderId")}
    )
    return identifier | summary


def _dry_run_response(order: OrderRequest) -> dict[str, Any]:
    response = {
        "status": "VALIDATED",
        "symbol": order.symbol,
        "side": order.side,
        "type": order.order_type,
        "executedQty": "0",
        "avgPrice": "0",
    }
    identifier = (
        {"algoId": "DRY-RUN"}
        if order.order_type == "STOP_LIMIT"
        else {"orderId": "DRY-RUN"}
    )
    return identifier | response


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logger = configure_logging(args.log_file)

    try:
        order = validate_order(
            symbol=args.symbol,
            side=args.side,
            order_type=args.order_type,
            quantity=args.quantity,
            price=args.price,
            stop_price=args.stop_price,
            time_in_force=args.time_in_force,
        )
        _print_fields("Order request summary:", order.summary())

        if args.dry_run:
            logger.info("Dry-run order request | params=%s", order.to_api_params())
            response = _dry_run_response(order)
            logger.info("Dry-run order response | body=%s", response)
            _print_fields("Order response details:", _response_summary(response))
            print("SUCCESS: Order is valid. Dry run only; nothing was sent to Binance.")
            return 0

        client = BinanceFuturesClient(
            api_key=os.getenv("BINANCE_API_KEY", ""),
            api_secret=os.getenv("BINANCE_API_SECRET", ""),
            base_url=DEFAULT_BASE_URL,
            logger=logger,
        )
        response = client.place_order(order)
        _print_fields("Order response details:", _response_summary(response))
        print("SUCCESS: Order submitted to Binance Futures Testnet.")
        return 0
    except TradingBotError as exc:
        logger.error("Order failed | error=%s", exc)
        print(f"FAILURE: {exc}", file=sys.stderr)
        return 1
    finally:
        close_logging(logger)


if __name__ == "__main__":
    raise SystemExit(main())
