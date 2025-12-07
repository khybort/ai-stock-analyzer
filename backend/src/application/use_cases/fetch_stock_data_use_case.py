"""Fetch stock data use case"""
from typing import Optional
from datetime import datetime
from src.domain.entities.stock import Stock, StockPrice
from src.domain.repositories.stock_repository import IStockRepository
from src.domain.value_objects.symbol import Symbol
from src.domain.value_objects.price import Price
from decimal import Decimal


class FetchStockDataUseCase:
    """Use case for fetching stock data"""
    
    def __init__(self, stock_repository: IStockRepository):
        self._stock_repository = stock_repository
    
    async def execute(
        self,
        symbol: str,
        exchange: Optional[str] = None,
    ) -> Optional[Stock]:
        """Fetch stock by symbol"""
        try:
            symbol_obj = Symbol(symbol)
            stock = await self._stock_repository.get_by_symbol(symbol_obj, exchange)
            return stock
        except ValueError:
            return None
    
    async def get_latest_price(self, stock_id: int) -> Optional[StockPrice]:
        """Get latest price for stock"""
        return await self._stock_repository.get_latest_price(stock_id)
    
    async def search_stocks(self, query: str, limit: int = 10) -> list[Stock]:
        """Search stocks"""
        if not query or len(query.strip()) < 1:
            return []
        return await self._stock_repository.search(query.strip(), limit)

