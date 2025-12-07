"""Stock entity"""
from datetime import datetime
from typing import Optional
from decimal import Decimal


class Stock:
    """Stock domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        symbol: str,
        name: str,
        exchange: str,
        sector: Optional[str] = None,
        industry: Optional[str] = None,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.symbol = symbol.upper()
        self.name = name
        self.exchange = exchange
        self.sector = sector
        self.industry = industry
        self.created_at = created_at or datetime.utcnow()
    
    def __eq__(self, other):
        if not isinstance(other, Stock):
            return False
        return self.symbol == other.symbol and self.exchange == other.exchange
    
    def __hash__(self):
        return hash((self.symbol, self.exchange))


class StockPrice:
    """Stock price value object"""
    
    def __init__(
        self,
        stock_id: int,
        price: Decimal,
        volume: int,
        timestamp: datetime,
        open_price: Optional[Decimal] = None,
        high_price: Optional[Decimal] = None,
        low_price: Optional[Decimal] = None,
        close_price: Optional[Decimal] = None,
    ):
        self.stock_id = stock_id
        self.price = price
        self.volume = volume
        self.timestamp = timestamp
        self.open_price = open_price
        self.high_price = high_price
        self.low_price = low_price
        self.close_price = close_price
    
    def calculate_change_percent(self, previous_price: Decimal) -> Decimal:
        """Calculate price change percentage"""
        if previous_price == 0:
            return Decimal("0")
        return ((self.price - previous_price) / previous_price) * 100

