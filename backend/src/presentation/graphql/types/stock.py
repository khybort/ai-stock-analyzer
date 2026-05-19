"""
GraphQL Stock Types
"""
from datetime import datetime
from decimal import Decimal
from typing import List, Optional

import strawberry


@strawberry.type
class StockPriceType:
    """Stock price GraphQL type"""

    stock_id: int
    price: Decimal
    volume: int
    timestamp: datetime
    open_price: Optional[Decimal] = None
    high_price: Optional[Decimal] = None
    low_price: Optional[Decimal] = None
    close_price: Optional[Decimal] = None
    change_percent: Optional[Decimal] = None


@strawberry.type
class StockType:
    """Stock GraphQL type"""

    id: int
    symbol: str
    name: str
    exchange: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    created_at: datetime
    current_price: Optional[StockPriceType] = None
    price_history: Optional[List[StockPriceType]] = None
