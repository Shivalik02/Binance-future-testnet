"""Core trading bot components."""

from trading_bot.bot.client import BinanceFuturesClient
from trading_bot.bot.orders import OrderRequest

__all__ = ["BinanceFuturesClient", "OrderRequest"]
