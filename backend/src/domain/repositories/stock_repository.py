"""Stock repository interface"""
from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime
from src.domain.entities.stock import Stock, StockPrice
from src.domain.value_objects.symbol import Symbol
from src.domain.value_objects.time_range import TimeRange


class IStockRepository(ABC):
    """Stock repository interface"""
    
    @abstractmethod
    async def create(self, stock: Stock) -> Stock:
        """Create a new stock"""
        pass
    
    @abstractmethod
    async def get_by_id(self, stock_id: int) -> Optional[Stock]:
        """Get stock by ID"""
        pass
    
    @abstractmethod
    async def get_by_symbol(self, symbol: Symbol, exchange: Optional[str] = None) -> Optional[Stock]:
        """Get stock by symbol"""
        pass
    
    @abstractmethod
    async def search(self, query: str, limit: int = 10) -> List[Stock]:
        """Search stocks by name or symbol"""
        pass
    
    @abstractmethod
    async def update(self, stock: Stock) -> Stock:
        """Update stock"""
        pass
    
    @abstractmethod
    async def add_price(self, price: StockPrice) -> StockPrice:
        """Add stock price data"""
        pass
    
    @abstractmethod
    async def get_latest_price(self, stock_id: int) -> Optional[StockPrice]:
        """Get latest price for stock"""
        pass
    
    @abstractmethod
    async def get_prices_in_range(
        self,
        stock_id: int,
        time_range: TimeRange,
    ) -> List[StockPrice]:
        """Get prices within time range"""
        pass
    
    @abstractmethod
    async def get_prices_by_timestamp(
        self,
        stock_id: int,
        start: datetime,
        end: datetime,
    ) -> List[StockPrice]:
        """Get prices between timestamps"""
        pass

