"""Stock DTOs"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from decimal import Decimal


class StockResponse(BaseModel):
    """Stock response"""
    id: int
    symbol: str
    name: str
    exchange: str
    sector: Optional[str] = None
    industry: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class StockPriceResponse(BaseModel):
    """Stock price response"""
    stock_id: int
    price: Decimal
    volume: int
    timestamp: datetime
    open_price: Optional[Decimal] = None
    high_price: Optional[Decimal] = None
    low_price: Optional[Decimal] = None
    close_price: Optional[Decimal] = None
    change_percent: Optional[Decimal] = None
    
    class Config:
        from_attributes = True


class StockSearchRequest(BaseModel):
    """Stock search request"""
    query: str = Field(..., min_length=1, max_length=100)
    limit: int = Field(default=10, ge=1, le=50)


class StockHistoryRequest(BaseModel):
    """Stock history request"""
    symbol: str
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    interval: str = Field(default="1d", pattern="^(1m|5m|15m|1h|1d|1w|1mo)$")


class StockListResponse(BaseModel):
    """Stock list response"""
    stocks: list[StockResponse]
    total: int
    page: int
    page_size: int

