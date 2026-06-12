"""Application-specific exceptions."""


class TradingBotError(Exception):
    """Base exception for expected application errors."""


class ValidationError(TradingBotError):
    """Raised when order input is invalid."""


class ConfigurationError(TradingBotError):
    """Raised when required application configuration is missing."""


class NetworkError(TradingBotError):
    """Raised when Binance cannot be reached."""


class BinanceAPIError(TradingBotError):
    """Raised when Binance returns an API error."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        error_code: int | None = None,
        execution_status_unknown: bool = False,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.execution_status_unknown = execution_status_unknown

    def __str__(self) -> str:
        details = []
        if self.status_code is not None:
            details.append(f"HTTP {self.status_code}")
        if self.error_code is not None:
            details.append(f"Binance code {self.error_code}")
        prefix = f"{', '.join(details)}: " if details else ""
        suffix = " Order execution status may be unknown; verify before retrying." if self.execution_status_unknown else ""
        return f"{prefix}{super().__str__()}{suffix}"
