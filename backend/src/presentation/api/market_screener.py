"""Market Screener API - Discover stocks across the entire market"""
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from src.infrastructure.database.base import get_db
from src.infrastructure.external.market_screener import market_screener
from src.presentation.api.auth import get_current_user

router = APIRouter(prefix="/market", tags=["Market Screener"])


class StockResult(BaseModel):
    symbol: str
    name: str
    price: float
    change: float
    change_percent: float
    volume: int
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    sector: Optional[str] = None
    industry: Optional[str] = None
    rsi: Optional[float] = None
    macd: Optional[Dict[str, float]] = None
    trend: Optional[Dict[str, Any]] = None


class ScreenerResponse(BaseModel):
    screener_type: str
    description: str
    count: int
    stocks: List[StockResult]


class DiscoveryResponse(BaseModel):
    total: int
    filters_applied: dict
    stocks: List[StockResult]


@router.get("/screeners", summary="List available screeners")
async def list_screeners(
    current_user: dict = Depends(get_current_user),
):
    """Get list of all available market screeners"""
    return {
        "screeners": market_screener.get_available_screeners(),
        "risk_profiles": market_screener.get_risk_profiles(),
    }


@router.get("/screener/{screener_type}", response_model=ScreenerResponse)
async def get_screener_results(
    screener_type: str,
    count: int = Query(default=25, ge=5, le=100),
    current_user: dict = Depends(get_current_user),
):
    """
    Get stocks from a specific Yahoo Finance screener
    
    Available types:
    - day_gainers: Stocks up more than 3%
    - day_losers: Stocks down more than 3%
    - most_actives: Highest trading volume
    - undervalued_growth_stocks: Low P/E with growth
    - growth_technology_stocks: Tech sector growth
    - undervalued_large_caps: Big companies, low valuation
    - aggressive_small_caps: High risk, high reward
    - small_cap_gainers: Small caps moving up
    - portfolio_anchors: Stable dividend stocks
    """
    available = market_screener.get_available_screeners()
    
    if screener_type not in available:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid screener type. Available: {list(available.keys())}"
        )
    
    stocks = await market_screener.get_screener(screener_type, count)
    
    return ScreenerResponse(
        screener_type=screener_type,
        description=available[screener_type],
        count=len(stocks),
        stocks=[StockResult(**s) for s in stocks]
    )


@router.get("/trending", response_model=ScreenerResponse)
async def get_trending_stocks(
    count: int = Query(default=20, ge=5, le=50),
    current_user: dict = Depends(get_current_user),
):
    """Get real-time trending stocks from Yahoo Finance"""
    stocks = await market_screener.get_trending(count)
    
    return ScreenerResponse(
        screener_type="trending",
        description="Real-time trending stocks",
        count=len(stocks),
        stocks=[StockResult(**s) for s in stocks]
    )


@router.get("/gainers", response_model=ScreenerResponse)
async def get_top_gainers(
    count: int = Query(default=25, ge=5, le=50),
    current_user: dict = Depends(get_current_user),
):
    """Get today's top gaining stocks"""
    stocks = await market_screener.get_day_gainers(count)
    
    return ScreenerResponse(
        screener_type="day_gainers",
        description="Today's top gaining stocks",
        count=len(stocks),
        stocks=[StockResult(**s) for s in stocks]
    )


@router.get("/losers", response_model=ScreenerResponse)
async def get_top_losers(
    count: int = Query(default=25, ge=5, le=50),
    current_user: dict = Depends(get_current_user),
):
    """Get today's top losing stocks"""
    stocks = await market_screener.get_day_losers(count)
    
    return ScreenerResponse(
        screener_type="day_losers",
        description="Today's top losing stocks",
        count=len(stocks),
        stocks=[StockResult(**s) for s in stocks]
    )


@router.get("/most-active", response_model=ScreenerResponse)
async def get_most_active(
    count: int = Query(default=25, ge=5, le=50),
    current_user: dict = Depends(get_current_user),
):
    """Get most actively traded stocks"""
    stocks = await market_screener.get_most_active(count)
    
    return ScreenerResponse(
        screener_type="most_actives",
        description="Most actively traded stocks",
        count=len(stocks),
        stocks=[StockResult(**s) for s in stocks]
    )


@router.get("/discover", response_model=DiscoveryResponse)
async def discover_stocks(
    risk_level: Optional[str] = Query(default=None, description="Risk level: conservative, moderate, aggressive, very_aggressive"),
    sector: Optional[str] = Query(default=None, description="Filter by sector"),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    min_volume: Optional[int] = Query(default=None, ge=0),
    min_market_cap: Optional[int] = Query(default=None, ge=0),
    rsi_min: Optional[float] = Query(default=None, ge=0, le=100, description="Minimum RSI value"),
    rsi_max: Optional[float] = Query(default=None, ge=0, le=100, description="Maximum RSI value"),
    macd_signal: Optional[str] = Query(default=None, pattern="^(bullish|bearish)$", description="MACD signal direction"),
    trend_direction: Optional[str] = Query(default=None, pattern="^(uptrend|downtrend|neutral)$", description="Price trend direction"),
    current_user: dict = Depends(get_current_user),
):
    """
    Advanced stock discovery with filters
    
    Combines multiple screeners for comprehensive discovery.
    Perfect for finding stocks you didn't know about!
    """
    stocks = await market_screener.discover_stocks(
        sector=sector,
        min_price=min_price,
        max_price=max_price,
        min_volume=min_volume,
        min_market_cap=min_market_cap,
        risk_level=risk_level,
        rsi_min=rsi_min,
        rsi_max=rsi_max,
        macd_signal=macd_signal,
        trend_direction=trend_direction,
    )
    
    filters = {
        "risk_level": risk_level,
        "sector": sector,
        "min_price": min_price,
        "max_price": max_price,
        "min_volume": min_volume,
        "min_market_cap": min_market_cap,
        "rsi_min": rsi_min,
        "rsi_max": rsi_max,
        "macd_signal": macd_signal,
        "trend_direction": trend_direction,
    }
    # Remove None values
    filters = {k: v for k, v in filters.items() if v is not None}
    
    return DiscoveryResponse(
        total=len(stocks),
        filters_applied=filters,
        stocks=[StockResult(**s) for s in stocks]
    )


@router.get("/by-risk/{risk_level}", response_model=DiscoveryResponse)
async def get_stocks_by_risk_profile(
    risk_level: str,
    count: int = Query(default=10, ge=5, le=25),
    sector: Optional[str] = Query(default=None, description="Filter by sector"),
    current_user: dict = Depends(get_current_user),
):
    """
    Get stocks matching a specific risk profile
    
    Risk levels:
    - conservative: Low risk, stable stocks
    - moderate: Balanced risk/reward
    - aggressive: Higher risk for higher returns
    - very_aggressive: Maximum risk tolerance
    """
    valid_levels = ["conservative", "moderate", "aggressive", "very_aggressive"]
    
    if risk_level not in valid_levels:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid risk level. Choose from: {valid_levels}"
        )
    
    results = await market_screener.get_by_risk_profile(risk_level, count)
    
    # Flatten results
    all_stocks = []
    for screener_type, stocks in results.items():
        for stock in stocks:
            stock['source_screener'] = screener_type
            all_stocks.append(stock)
    
    # Apply sector filter if provided
    if sector:
        all_stocks = [s for s in all_stocks if s.get('sector', '').lower() == sector.lower()]
    
    filters = {
        "risk_level": risk_level,
        "sector": sector,
    }
    filters = {k: v for k, v in filters.items() if v is not None}
    
    return DiscoveryResponse(
        total=len(all_stocks),
        filters_applied=filters,
        stocks=[StockResult(**s) for s in all_stocks]
    )

