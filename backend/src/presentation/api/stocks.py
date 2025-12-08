"""Stock endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.application.use_cases.fetch_stock_data_use_case import FetchStockDataUseCase
from src.application.dtos.stock import (
    StockResponse,
    StockPriceResponse,
    StockSearchRequest,
    StockListResponse,
)
from src.presentation.middleware.auth import get_current_user
from src.infrastructure.external.yahoo_finance import YahooFinanceClient
from src.infrastructure.cache.redis_cache import cache

router = APIRouter()


@router.get("/search", response_model=StockListResponse)
async def search_stocks(
    q: str = Query(..., min_length=1, max_length=100),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Search stocks using Yahoo Finance autocomplete API"""
    # Check cache first (if available)
    cache_key = f"stock_search:{q}:{limit}"
    try:
        cached = await cache.get(cache_key)
        if cached:
            return StockListResponse(**cached)
    except Exception:
        pass  # Cache unavailable, continue without it
    
    # Search from Yahoo Finance
    yahoo_client = YahooFinanceClient()
    search_results = await yahoo_client.search_stocks(q, limit)
    
    # Convert to Stock entities and save to database
    stock_repo = StockRepository(db)
    stocks = []
    for result in search_results:
        from src.domain.value_objects.symbol import Symbol
        symbol_obj = Symbol(result['symbol'])
        
        # Check if stock exists in database
        existing_stock = await stock_repo.get_by_symbol(symbol_obj)
        if existing_stock:
            stocks.append(existing_stock)
        else:
            # Create new stock
            stock_entity = yahoo_client.to_stock_entity(result['symbol'], result)
            new_stock = await stock_repo.create(stock_entity)
            stocks.append(new_stock)
    
    response = StockListResponse(
        stocks=[
            StockResponse(
                id=stock.id,
                symbol=stock.symbol,
                name=stock.name,
                exchange=stock.exchange,
                sector=stock.sector,
                industry=stock.industry,
                created_at=stock.created_at,
            )
            for stock in stocks
        ],
        total=len(stocks),
        page=1,
        page_size=limit,
    )
    
    # Cache for 5 minutes (if available)
    try:
        await cache.set(cache_key, response.dict(), ttl=300)
    except Exception:
        pass  # Cache unavailable, continue without it
    
    return response


@router.get("/{symbol}", response_model=StockResponse)
async def get_stock(
    symbol: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get stock by symbol"""
    use_case = FetchStockDataUseCase(StockRepository(db))
    stock = await use_case.execute(symbol)
    
    if not stock:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Stock {symbol} not found",
        )
    
    return StockResponse(
        id=stock.id,
        symbol=stock.symbol,
        name=stock.name,
        exchange=stock.exchange,
        sector=stock.sector,
        industry=stock.industry,
        created_at=stock.created_at,
    )


@router.get("/{symbol}/price", response_model=StockPriceResponse)
async def get_stock_price(
    symbol: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get current stock price"""
    # Check cache first (optional - continue if cache unavailable)
    cache_key = f"stock:{symbol}:price"
    try:
        cached_price = await cache.get(cache_key)
        if cached_price:
            return StockPriceResponse(**cached_price)
    except Exception:
        cached_price = None  # Cache unavailable, continue without it
    
    # Fetch from Yahoo Finance
    yahoo_client = YahooFinanceClient()
    price_data = await yahoo_client.get_current_price(symbol)
    
    if not price_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Price data not available for {symbol}",
        )
    
    # Get or create stock
    use_case = FetchStockDataUseCase(StockRepository(db))
    stock = await use_case.execute(symbol)
    
    if not stock:
        # Create stock from Yahoo data
        info = await yahoo_client.get_stock_info(symbol)
        if info:
            stock = yahoo_client.to_stock_entity(symbol, info)
            stock_repo = StockRepository(db)
            stock = await stock_repo.create(stock)
    
    # Save price to database
    if stock and stock.id:
        price_entity = yahoo_client.to_stock_price_entity(stock.id, price_data)
        stock_repo = StockRepository(db)
        await stock_repo.add_price(price_entity)
    
    # Cache for 1 minute (optional - continue if cache unavailable)
    response_data = {
        "stock_id": stock.id if stock else 0,
        "price": price_data["price"],
        "volume": price_data["volume"],
        "timestamp": price_data["timestamp"].isoformat(),
        "open_price": price_data.get("open"),
        "high_price": price_data.get("high"),
        "low_price": price_data.get("low"),
        "close_price": price_data.get("close"),
    }
    try:
        await cache.set(cache_key, response_data, ttl=60)
    except Exception:
        pass  # Cache unavailable, continue without it
    
    return StockPriceResponse(**response_data)


@router.get("/{symbol}/history")
async def get_stock_history(
    symbol: str,
    period: str = Query(default="1mo", pattern="^(1d|5d|1mo|3mo|6mo|1y|2y|5y)$"),
    interval: str = Query(default="1d", pattern="^(1m|5m|15m|1h|1d|1w|1mo)$"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get stock historical data"""
    cache_key = f"stock:{symbol}:history:{period}:{interval}"
    try:
        cached_data = await cache.get(cache_key)
        if cached_data:
            return cached_data
    except Exception:
        cached_data = None  # Cache unavailable, continue without it
    
    yahoo_client = YahooFinanceClient()
    history = await yahoo_client.get_historical_data(symbol, period, interval)
    
    if not history:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Historical data not available for {symbol}",
        )
    
    # Cache for 5 minutes (optional - continue if cache unavailable)
    try:
        await cache.set(cache_key, history, ttl=300)
    except Exception:
        pass  # Cache unavailable, continue without it
    
    return history

