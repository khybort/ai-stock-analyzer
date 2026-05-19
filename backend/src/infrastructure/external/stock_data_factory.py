"""Factory for selecting the active `IStockDataClient` implementation.

Pick the provider via `settings.STOCK_DATA_PROVIDER` (env: STOCK_DATA_PROVIDER).
Supported values:
    - "yfinance"    (default) — uses the maintained yfinance package
    - "yahoo_http"            — direct aiohttp + manual crumb implementation
"""
from __future__ import annotations

import logging

from src.config import settings
from src.domain.repositories.stock_data_client import IStockDataClient

logger = logging.getLogger(__name__)


def get_stock_data_client() -> IStockDataClient:
    """Return a stock-data client matching settings.STOCK_DATA_PROVIDER."""
    provider = (settings.STOCK_DATA_PROVIDER or "yfinance").lower()

    if provider == "yfinance":
        from src.infrastructure.external.yfinance_client import YFinanceClient

        return YFinanceClient()

    if provider == "yahoo_http":
        from src.infrastructure.external.yahoo_http_client import YahooHTTPClient

        return YahooHTTPClient()

    logger.warning(f"Unknown STOCK_DATA_PROVIDER '{provider}', falling back to yfinance")
    from src.infrastructure.external.yfinance_client import YFinanceClient

    return YFinanceClient()
