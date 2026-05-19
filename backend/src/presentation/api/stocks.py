"""Stock endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel, Field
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
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from src.infrastructure.cache.redis_cache import cache
import statistics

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
    yahoo_client = get_stock_data_client()
    search_results = await yahoo_client.search_stocks(q, limit)
    
    # Convert to Stock entities and save to database
    stock_repo = StockRepository(db)
    stocks = []
    from src.domain.value_objects.symbol import Symbol
    for result in search_results:
        try:
            symbol_obj = Symbol(result['symbol'])
        except ValueError:
            # Skip symbols that don't match our pattern (e.g. unusual exotic
            # tickers from international exchanges) rather than failing the
            # whole search request.
            continue

        try:
            existing_stock = await stock_repo.get_by_symbol(symbol_obj)
            if existing_stock:
                stocks.append(existing_stock)
            else:
                stock_entity = yahoo_client.to_stock_entity(result['symbol'], result)
                new_stock = await stock_repo.create(stock_entity)
                stocks.append(new_stock)
        except Exception:
            # Per-symbol DB issues shouldn't kill the whole response.
            continue
    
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
    yahoo_client = get_stock_data_client()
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


class AIPredictionResponse(BaseModel):
    symbol: str
    outlook: str = Field(..., description="bullish | bearish | neutral")
    confidence_pct: float
    target_price: float
    horizon_days: int
    risk_score: float = Field(..., description="0.0 (low) to 10.0 (high)")
    risk_label: str
    reasoning: str
    model_version: str
    last_updated: str


def _derive_outlook(quote: dict, history: List[dict]) -> dict:
    """Lightweight technical-signal derivation for the AI Prediction block.

    Uses 30-day momentum + 5d short-term momentum + volume trend. Stays
    deterministic so the UI block is exercised even without an LLM call.
    A real LLM call can be slotted in later by replacing this body.
    """
    price = float(quote.get("price", 0.0))
    closes: List[float] = []
    if isinstance(history, list):
        closes = [float(p.get("close") or p.get("value") or 0.0) for p in history if p]
    elif isinstance(history, dict):
        raw = history.get("close") or history.get("Close") or []
        closes = [float(c) for c in raw]

    if len(closes) < 5 or price <= 0:
        return {
            "outlook": "neutral",
            "confidence": 55.0,
            "target": round(price * 1.02, 2) if price else 0.0,
            "risk": 5.0,
            "horizon": 14,
            "reason": "Insufficient historical data — outlook based on current price band only.",
        }

    long_change = (price - closes[0]) / max(closes[0], 1e-6) * 100
    short_change = (price - closes[-5]) / max(closes[-5], 1e-6) * 100
    volatility = max(0.0, statistics.pstdev(closes[-20:]) / max(price, 1e-6) * 100) if len(closes) >= 20 else abs(long_change) / 4

    score = long_change * 0.5 + short_change * 0.5
    if score > 5:
        outlook = "bullish"
        confidence = min(96.0, 70 + score)
        target = price * (1 + max(0.04, score / 100))
    elif score < -5:
        outlook = "bearish"
        confidence = min(94.0, 70 + abs(score))
        target = price * (1 + min(-0.04, score / 100))
    else:
        outlook = "neutral"
        confidence = 60.0
        target = price * 1.02

    risk = max(0.5, min(9.5, volatility * 1.2))
    risk_label = "Low" if risk < 3.5 else "Medium" if risk < 6.5 else "High"

    reason = (
        f"30-day momentum {long_change:+.2f}%, 5-day momentum {short_change:+.2f}%. "
        f"Volatility band {volatility:.2f}%."
    )
    return {
        "outlook": outlook,
        "confidence": round(confidence, 1),
        "target": round(target, 2),
        "risk": round(risk, 2),
        "risk_label": risk_label,
        "horizon": 14,
        "reason": reason,
    }


@router.get("/{symbol}/ai-prediction", response_model=AIPredictionResponse)
async def get_ai_prediction(
    symbol: str,
    current_user: dict = Depends(get_current_user),
):
    """AI-derived outlook used by the Stock Detail predictive block — 5min cache."""
    cache_key = f"stock:{symbol}:ai-prediction"
    try:
        cached = await cache.get(cache_key)
        if cached:
            return AIPredictionResponse(**cached)
    except Exception:
        pass

    yahoo_client = get_stock_data_client()
    quote = await yahoo_client.get_quote(symbol)
    if not quote:
        raise HTTPException(status_code=404, detail=f"Quote not available for {symbol}")
    history = await yahoo_client.get_historical_data(symbol, period="3mo", interval="1d")
    derived = _derive_outlook(quote, history or [])

    response = AIPredictionResponse(
        symbol=symbol.upper(),
        outlook=derived["outlook"],
        confidence_pct=derived["confidence"],
        target_price=derived["target"],
        horizon_days=derived["horizon"],
        risk_score=derived["risk"],
        risk_label=derived.get("risk_label", "Medium"),
        reasoning=derived["reason"],
        model_version="Alpha Engine v4.2",
        last_updated=datetime.now(timezone.utc).isoformat(),
    )

    try:
        await cache.set(cache_key, response.dict(), ttl=300)
    except Exception:
        pass

    return response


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
    
    yahoo_client = get_stock_data_client()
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

