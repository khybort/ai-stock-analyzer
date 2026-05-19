"""Abstract stock data client interface.

Defines the contract that every stock-data provider must satisfy. Concrete
implementations live in `infrastructure/external/` and are selected by the
factory in `stock_data_factory.py` based on `settings.STOCK_DATA_PROVIDER`.

Adding a new provider:
    1. Implement IStockDataClient in a new file.
    2. Register it in stock_data_factory.get_stock_data_client().
    3. Add the provider name to the STOCK_DATA_PROVIDER docstring in config.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from src.domain.entities.stock import Stock, StockPrice


class IStockDataClient(ABC):
    """Provider-agnostic stock data interface."""

    @abstractmethod
    async def search_stocks(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Search by name/symbol. Returns [{symbol, name, exchange, sector, industry}]."""

    @abstractmethod
    async def get_stock_info(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Company metadata: name, exchange, sector, industry, market_cap, pe_ratio."""

    @abstractmethod
    async def get_current_price(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Latest quote: price, volume, open/high/low/close, change, change_percent, timestamp."""

    @abstractmethod
    async def get_historical_data(
        self,
        symbol: str,
        period: str = "1mo",
        interval: str = "1d",
    ) -> Optional[List[Dict[str, Any]]]:
        """Historical OHLCV bars. Returns [{timestamp, price, open, high, low, close, volume}]."""

    @abstractmethod
    async def get_quote(self, symbol: str) -> Optional[Dict[str, Any]]:
        """Comprehensive quote (price + fundamentals: PE, EPS, dividend_yield, 52w range)."""

    @abstractmethod
    async def get_multiple_quotes(self, symbols: List[str]) -> Dict[str, Dict[str, Any]]:
        """Batch quotes keyed by symbol: {price, change, change_percent, volume}."""

    def to_stock_entity(self, symbol: str, info: Dict[str, Any]) -> Stock:
        """Convert provider info dict to domain Stock entity. Same shape across providers."""
        return Stock(
            id=None,
            symbol=symbol.upper(),
            name=info.get("name", ""),
            exchange=info.get("exchange", ""),
            sector=info.get("sector"),
            industry=info.get("industry"),
        )

    def to_stock_price_entity(self, stock_id: int, price_data: Dict[str, Any]) -> StockPrice:
        """Convert provider price dict to domain StockPrice entity."""
        from decimal import Decimal

        return StockPrice(
            stock_id=stock_id,
            price=Decimal(str(price_data["price"])),
            volume=price_data["volume"],
            timestamp=price_data["timestamp"],
            open_price=Decimal(str(price_data.get("open", price_data["price"]))),
            high_price=Decimal(str(price_data.get("high", price_data["price"]))),
            low_price=Decimal(str(price_data.get("low", price_data["price"]))),
            close_price=Decimal(str(price_data.get("close", price_data["price"]))),
        )
