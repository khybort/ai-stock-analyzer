"""
Dynamic Portfolios & Trading Signals API
ALL DATA IS REAL-TIME - No hardcoded or mock data
"""
from datetime import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.external.portfolio_data import portfolio_service
from src.infrastructure.external.portfolio_data_sources import enhanced_portfolio_service
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from src.infrastructure.services.technical_analysis import TechnicalAnalysisService
from src.presentation.middleware.auth import get_current_user

router = APIRouter(prefix="/portfolios", tags=["Portfolios & Signals"])


# Response Models
class HoldingResponse(BaseModel):
    symbol: Optional[str] = None
    name: str
    cusip: Optional[str] = None
    weight_percent: float
    shares: Optional[int] = None
    value: Optional[float] = None
    current_price: Optional[float] = None
    daily_change_percent: Optional[float] = None
    sector: Optional[str] = None


class PortfolioResponse(BaseModel):
    id: int
    name: str
    manager: Optional[str] = None
    description: Optional[str] = ""
    strategy: Optional[str] = ""
    type: Optional[str] = None  # "13f" or "etf"
    status: Optional[str] = "available"  # "available" | "unavailable"
    error: Optional[str] = None
    holdings_count: int = 0
    holdings: List[HoldingResponse] = []
    daily_return_percent: Optional[float] = None
    weekly_return_percent: Optional[float] = None
    monthly_return_percent: Optional[float] = None
    total_value: Optional[float] = None
    top_sector: Optional[str] = None
    sector_diversification: Optional[Dict[str, float]] = None
    industry_diversification: Optional[Dict[str, float]] = None
    market_cap_distribution: Optional[Dict[str, int]] = None
    portfolio_metrics: Optional[Dict[str, Any]] = None
    filing_date: Optional[str] = None
    filing_history: Optional[List[Dict[str, Any]]] = None
    company_info: Optional[Dict[str, Any]] = None
    data_source: Optional[str] = None
    last_updated: Optional[str] = None


class InvestorSearchResult(BaseModel):
    cik: Optional[str] = None
    ticker: Optional[str] = None
    name: str
    type: Optional[str] = None
    source: Optional[str] = None


class SignalResponse(BaseModel):
    id: int
    stock_id: int
    stock_symbol: str
    stock_name: Optional[str] = None
    signal_type: str
    strength: int
    confidence: float
    reasoning: str
    price_target: Optional[float] = None
    current_price: Optional[float] = None
    potential_return: Optional[float] = None
    risk_level: str
    time_horizon: str
    created_at: datetime


class SignalsListResponse(BaseModel):
    strong_signals: List[SignalResponse]
    recent_signals: List[SignalResponse]
    total_signals: int


# Endpoints
@router.get("/search", response_model=List[InvestorSearchResult])
async def search_investors(
    q: str = Query(..., min_length=2, description="Search query"),
    type: Optional[str] = Query(
        default=None, description="Filter by type: institution, etf, or all"
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    Enhanced search for institutional investors and ETFs
    Searches across multiple data sources (SEC EDGAR, FMP, Polygon)
    """
    filters = {"type": type} if type else None
    results = await enhanced_portfolio_service.enhanced_search_investors(q, filters)

    return [
        InvestorSearchResult(
            cik=r.get("cik"),
            ticker=r.get("ticker"),
            name=r.get("name", ""),
            type=r.get("type", "institution"),
            source=r.get("source", "sec"),
        )
        for r in results
    ]


@router.get("/famous", response_model=List[PortfolioResponse])
async def get_famous_portfolios(current_user: dict = Depends(get_current_user)):
    """
    Get famous investor portfolios with REAL DATA.

    Returns the full curated universe (currently 8 investors + 7 ETFs).
    Portfolios whose upstream fetch fails are still returned with
    ``status="unavailable"`` so the UI can render a placeholder and retry,
    rather than silently shrinking the list.
    """
    portfolios = await portfolio_service.get_famous_portfolios()

    responses = []
    for p in portfolios:
        holdings = [
            HoldingResponse(
                symbol=h.get("symbol"),
                name=h.get("name", "Unknown"),
                cusip=h.get("cusip"),
                weight_percent=h.get("weight_percent", 0),
                shares=h.get("shares"),
                value=h.get("value"),
                current_price=h.get("current_price"),
                daily_change_percent=h.get("daily_change_percent"),
                sector=h.get("sector"),
            )
            for h in p.get("holdings", [])
        ]

        responses.append(
            PortfolioResponse(
                id=p.get("id", 0),
                name=p.get("name", "Unknown"),
                manager=p.get("manager"),
                description=p.get("description", ""),
                strategy=p.get("strategy", ""),
                type=p.get("type"),
                status=p.get("status", "available"),
                error=p.get("error"),
                holdings_count=p.get("holdings_count", len(holdings)),
                holdings=holdings,
                daily_return_percent=p.get("daily_return_percent"),
                weekly_return_percent=p.get("weekly_return_percent"),
                monthly_return_percent=p.get("monthly_return_percent"),
                total_value=p.get("total_value"),
                top_sector=p.get("top_sector"),
                sector_diversification=p.get("sector_diversification"),
                filing_date=p.get("filing_date"),
                data_source=p.get("data_source"),
                last_updated=p.get("last_updated", datetime.utcnow().isoformat()),
            )
        )

    return responses


@router.get("/investor/{cik}", response_model=PortfolioResponse)
async def get_investor_portfolio(
    cik: str,
    comprehensive: bool = Query(
        default=True, description="Get comprehensive data from multiple sources"
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    Get any institutional investor's portfolio by CIK number
    Data is fetched from SEC EDGAR 13F filings and enhanced with additional sources
    """
    if comprehensive:
        portfolio = await enhanced_portfolio_service.get_comprehensive_investor_portfolio(cik)
    else:
        portfolio = await portfolio_service.get_investor_portfolio(cik)

    if "error" in portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=portfolio["error"])

    holdings = [
        HoldingResponse(
            symbol=h.get("symbol"),
            name=h.get("name", "Unknown"),
            cusip=h.get("cusip"),
            weight_percent=h.get("weight_percent", 0),
            shares=h.get("shares"),
            value=h.get("value"),
            current_price=h.get("current_price"),
            daily_change_percent=h.get("daily_change_percent"),
            sector=h.get("sector"),
        )
        for h in portfolio.get("holdings", [])
    ]

    # Calculate portfolio metrics if not already calculated
    portfolio_metrics = portfolio.get("portfolio_metrics")
    if not portfolio_metrics and holdings:
        portfolio_metrics = await enhanced_portfolio_service.calculate_portfolio_metrics(
            portfolio.get("holdings", [])
        )

    return PortfolioResponse(
        id=1,
        name=portfolio.get("name", "Unknown"),
        manager=portfolio.get("manager", "Unknown"),
        description=portfolio.get("description", ""),
        strategy=portfolio.get("strategy", "Institutional"),
        holdings_count=portfolio.get("holdings_count", len(holdings)),
        holdings=holdings,
        daily_return_percent=portfolio.get("daily_return_percent"),
        weekly_return_percent=portfolio.get("weekly_return_percent"),
        monthly_return_percent=portfolio.get("monthly_return_percent"),
        total_value=portfolio.get("total_value"),
        top_sector=portfolio.get("top_sector"),
        sector_diversification=portfolio.get("sector_diversification"),
        industry_diversification=portfolio.get("industry_diversification"),
        market_cap_distribution=portfolio.get("market_cap_distribution"),
        portfolio_metrics=portfolio_metrics,
        filing_date=portfolio.get("filing_date"),
        filing_history=portfolio.get("filing_history"),
        company_info=portfolio.get("company_info"),
        data_source=portfolio.get("data_source", "SEC EDGAR"),
        last_updated=portfolio.get("last_updated", datetime.utcnow().isoformat()),
    )


@router.get("/investor/{cik}/history", response_model=List[Dict[str, Any]])
async def get_investor_portfolio_history(
    cik: str,
    periods: int = Query(default=4, ge=1, le=8, description="Number of quarters to fetch"),
    current_user: dict = Depends(get_current_user),
):
    """
    Get historical portfolio performance from multiple 13F filings
    Shows portfolio evolution over time
    """
    history = await enhanced_portfolio_service.get_portfolio_performance_history(cik, periods)
    return history


@router.get("/investor/{cik}/metrics", response_model=Dict[str, Any])
async def get_investor_portfolio_metrics(cik: str, current_user: dict = Depends(get_current_user)):
    """
    Get comprehensive portfolio metrics and analytics
    """
    portfolio = await enhanced_portfolio_service.get_comprehensive_investor_portfolio(cik)

    if "error" in portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=portfolio["error"])

    holdings = portfolio.get("holdings", [])
    metrics = await enhanced_portfolio_service.calculate_portfolio_metrics(holdings)

    return {
        "portfolio_metrics": metrics,
        "sector_diversification": portfolio.get("sector_diversification", {}),
        "industry_diversification": portfolio.get("industry_diversification", {}),
        "market_cap_distribution": portfolio.get("market_cap_distribution", {}),
        "total_value": portfolio.get("total_value", 0),
        "holdings_count": len(holdings),
    }


@router.get("/etf/{symbol}", response_model=PortfolioResponse)
async def get_etf_portfolio(
    symbol: str,
    comprehensive: bool = Query(
        default=True, description="Get comprehensive data from multiple sources"
    ),
    current_user: dict = Depends(get_current_user),
):
    """
    Get any ETF's holdings dynamically
    Data is fetched from multiple sources (Yahoo Finance, ARK API, FMP, Polygon)
    """
    if comprehensive:
        portfolio = await enhanced_portfolio_service.get_comprehensive_etf_portfolio(symbol.upper())
    else:
        portfolio = await portfolio_service.get_etf_portfolio(symbol.upper())

    if "error" in portfolio:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=portfolio["error"])

    holdings = [
        HoldingResponse(
            symbol=h.get("symbol"),
            name=h.get("name", "Unknown"),
            weight_percent=h.get("weight_percent", 0),
            current_price=h.get("current_price"),
            daily_change_percent=h.get("daily_change_percent"),
            sector=h.get("sector"),
        )
        for h in portfolio.get("holdings", [])
    ]

    # Calculate portfolio metrics if comprehensive
    portfolio_metrics = None
    if comprehensive:
        portfolio_metrics = await enhanced_portfolio_service.calculate_portfolio_metrics(
            portfolio.get("holdings", [])
        )

    return PortfolioResponse(
        id=1,
        name=portfolio.get("name", symbol),
        manager="ETF",
        description=portfolio.get("description", f"Holdings for {symbol}"),
        strategy="ETF",
        holdings_count=portfolio.get("holdings_count", len(holdings)),
        holdings=holdings,
        daily_return_percent=portfolio.get("daily_return_percent"),
        weekly_return_percent=portfolio.get("weekly_return_percent"),
        monthly_return_percent=portfolio.get("monthly_return_percent"),
        total_value=portfolio.get("total_value"),
        top_sector=portfolio.get("top_sector"),
        sector_diversification=portfolio.get("sector_diversification"),
        industry_diversification=portfolio.get("industry_diversification"),
        market_cap_distribution=portfolio.get("market_cap_distribution"),
        portfolio_metrics=portfolio_metrics,
        filing_date=None,
        filing_history=None,
        company_info=portfolio.get("profile") if comprehensive else None,
        data_source=portfolio.get("data_source", "Yahoo Finance"),
        last_updated=portfolio.get("last_updated", datetime.utcnow().isoformat()),
    )


@router.get("/signals", response_model=SignalsListResponse)
async def get_trading_signals(
    limit: int = Query(default=20, ge=1, le=100),
    signal_type: Optional[str] = Query(
        default=None, pattern="^(strong_buy|buy|hold|sell|strong_sell)$"
    ),
    sector: Optional[str] = Query(default=None, description="Filter by sector"),
    risk_level: Optional[str] = Query(
        default=None, pattern="^(low|medium|high)$", description="Filter by risk level"
    ),
    min_price: Optional[float] = Query(default=None, ge=0, description="Minimum stock price"),
    max_price: Optional[float] = Query(default=None, ge=0, description="Maximum stock price"),
    date_from: Optional[datetime] = Query(
        default=None, description="Filter signals from this date"
    ),
    date_to: Optional[datetime] = Query(default=None, description="Filter signals until this date"),
    sort_by: Optional[str] = Query(
        default="strength-desc",
        pattern="^(strength-desc|strength-asc|confidence-desc|potential-desc|date-desc|date-asc)$",
        description="Sort order",
    ),
    search: Optional[str] = Query(default=None, description="Search by symbol or stock name"),
    min_confidence: Optional[float] = Query(
        default=None, ge=0.0, le=1.0, description="Minimum confidence (0.0-1.0)"
    ),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get AI-generated trading signals from REAL analysis and recommendations
    Based on actual completed analyses in the system. Returns the caller's
    own recommendations PLUS system-generated signals (user_id IS NULL).
    """
    from src.config import settings as cfg

    user_id = current_user["user_id"]

    # Default min_confidence to the configured signal threshold so the dashboard
    # only sees high-quality signals.
    effective_min_confidence = (
        min_confidence if min_confidence is not None else cfg.SIGNAL_MIN_CONFIDENCE
    )

    # Get real recommendations from database
    RecommendationRepository(db)
    analysis_repo = AnalysisRepository(db)

    # Get recent recommendations for all stocks
    from sqlalchemy import desc, or_, select

    from src.infrastructure.database.models.recommendation import RecommendationModel
    from src.infrastructure.database.models.stock import StockModel

    # Restrict to caller's own recs OR system-generated signals (user_id IS NULL).
    # min_confidence filter also applied at the SQL layer for efficiency.
    query = (
        select(RecommendationModel, StockModel)
        .join(StockModel, RecommendationModel.stock_id == StockModel.id)
        .where(
            or_(
                RecommendationModel.user_id == user_id,
                RecommendationModel.user_id.is_(None),
            ),
            RecommendationModel.confidence >= effective_min_confidence,
        )
        .order_by(desc(RecommendationModel.created_at))
        .limit(limit * 2)
    )

    result = await db.execute(query)
    rows = result.all()

    yahoo_client = get_stock_data_client()
    signals = []

    for rec, stock in rows:
        # Get current price and historical data
        price_data = await yahoo_client.get_current_price(stock.symbol)
        current_price = float(price_data["price"]) if price_data else None

        # Get historical data for technical analysis
        historical_data = await yahoo_client.get_historical_data(stock.symbol, "3mo", "1d")
        technical_summary = None
        technical_signals = []

        if historical_data and len(historical_data) >= 20:
            try:
                technical_summary = TechnicalAnalysisService.get_technical_summary(historical_data)
                technical_signals = technical_summary.get("signals", [])
            except Exception:
                # Continue without technical analysis if it fails
                pass

        # Get latest analysis for sentiment
        latest_analysis = await analysis_repo.get_latest_by_stock(stock.id)
        sentiment = "neutral"
        if latest_analysis and latest_analysis.result:
            sentiment = latest_analysis.result.get("sentiment", "neutral")

        # Determine signal type from recommendation
        rec_type = (
            rec.recommendation_type.value
            if hasattr(rec.recommendation_type, "value")
            else str(rec.recommendation_type)
        )

        # Map to signal type
        signal_map = {
            "strong_buy": ("strong_buy", 9),
            "buy": ("buy", 7),
            "hold": ("hold", 5),
            "sell": ("sell", 3),
            "strong_sell": ("strong_sell", 1),
        }
        sig_type, base_strength = signal_map.get(rec_type, ("hold", 5))

        # Enhance strength based on technical analysis
        strength = base_strength
        if technical_summary:
            # RSI adjustment
            rsi = technical_summary.get("rsi")
            if rsi:
                if rsi < 30 and sig_type in ["buy", "strong_buy"]:
                    strength += 1
                elif rsi > 70 and sig_type in ["sell", "strong_sell"]:
                    strength += 1

            # Trend adjustment
            trend = technical_summary.get("trend", {})
            trend_direction = trend.get("trend", "neutral")
            if trend_direction == "uptrend" and sig_type in ["buy", "strong_buy"]:
                strength += 1
            elif trend_direction == "downtrend" and sig_type in ["sell", "strong_sell"]:
                strength += 1

            # MACD adjustment
            macd = technical_summary.get("macd")
            if macd:
                if macd.get("histogram", 0) > 0 and sig_type in ["buy", "strong_buy"]:
                    strength += 0.5
                elif macd.get("histogram", 0) < 0 and sig_type in ["sell", "strong_sell"]:
                    strength += 0.5

        # Sentiment adjustment
        if sentiment in ["very_positive", "positive"] and sig_type in ["buy", "strong_buy"]:
            strength += 0.5
        elif sentiment in ["very_negative", "negative"] and sig_type in ["sell", "strong_sell"]:
            strength += 0.5

        strength = min(10, max(1, int(strength)))

        # Calculate potential return
        potential_return = None
        if rec.score and current_price:
            score = float(rec.score)
            if score > 7:
                potential_return = (score - 5) * 3
            elif score < 4:
                potential_return = (score - 5) * 3

        # Enhanced confidence calculation
        confidence = float(rec.confidence) if rec.confidence else 0.5

        # Boost confidence if technical signals align
        if technical_signals:
            aligned_signals = sum(
                1
                for s in technical_signals
                if (s["type"] in ["bullish", "oversold"] and sig_type in ["buy", "strong_buy"])
                or (s["type"] in ["bearish", "overbought"] and sig_type in ["sell", "strong_sell"])
            )
            if aligned_signals > 0:
                confidence = min(0.95, confidence + (aligned_signals * 0.1))

        # Determine risk level
        risk_level = "low" if confidence > 0.8 else "medium" if confidence > 0.6 else "high"

        # Enhanced reasoning with technical analysis
        reasoning_parts = [rec.reasoning or "AI-generated recommendation"]
        if technical_summary:
            trend_info = technical_summary.get("trend", {})
            if trend_info.get("trend") != "neutral":
                reasoning_parts.append(f"Technical trend: {trend_info.get('trend')}")
            if technical_signals:
                signal_types = [s["indicator"] for s in technical_signals[:2]]
                if signal_types:
                    reasoning_parts.append(f"Technical indicators: {', '.join(signal_types)}")
        if sentiment != "neutral":
            reasoning_parts.append(f"Market sentiment: {sentiment}")

        reasoning = " | ".join(reasoning_parts)

        signal = SignalResponse(
            id=rec.id,
            stock_id=rec.stock_id,
            stock_symbol=stock.symbol,
            stock_name=stock.name,
            signal_type=sig_type,
            strength=strength,
            confidence=round(confidence, 2),
            reasoning=reasoning,
            price_target=None,
            current_price=current_price,
            potential_return=round(potential_return, 2) if potential_return else None,
            risk_level=risk_level,
            time_horizon="medium",
            created_at=rec.created_at,
        )

        signals.append((signal, stock))  # Store stock info for filtering

    # Apply filters
    filtered_signals = []

    for signal, stock in signals:
        # Filter by signal type
        if signal_type and signal.signal_type != signal_type:
            continue

        # Filter by sector
        if sector and (not stock.sector or stock.sector.lower() != sector.lower()):
            continue

        # Filter by risk level
        if risk_level and signal.risk_level != risk_level:
            continue

        # Filter by price range
        if min_price is not None and (not signal.current_price or signal.current_price < min_price):
            continue
        if max_price is not None and (not signal.current_price or signal.current_price > max_price):
            continue

        # Filter by date range
        if date_from and signal.created_at < date_from:
            continue
        if date_to and signal.created_at > date_to:
            continue

        # Filter by search query
        if search:
            search_lower = search.lower()
            if search_lower not in signal.stock_symbol.lower() and (
                not signal.stock_name or search_lower not in signal.stock_name.lower()
            ):
                continue

        filtered_signals.append(signal)

    # Sort signals
    if sort_by == "strength-desc":
        filtered_signals.sort(key=lambda x: (x.strength, x.confidence), reverse=True)
    elif sort_by == "strength-asc":
        filtered_signals.sort(key=lambda x: (x.strength, x.confidence))
    elif sort_by == "confidence-desc":
        filtered_signals.sort(key=lambda x: (x.confidence, x.strength), reverse=True)
    elif sort_by == "potential-desc":
        filtered_signals.sort(key=lambda x: (x.potential_return or 0, x.strength), reverse=True)
    elif sort_by == "date-desc":
        filtered_signals.sort(key=lambda x: x.created_at, reverse=True)
    elif sort_by == "date-asc":
        filtered_signals.sort(key=lambda x: x.created_at)
    else:
        # Default: strength-desc
        filtered_signals.sort(key=lambda x: (x.strength, x.confidence), reverse=True)

    # Strong signals only (top 5 by strength)
    strong_signals = [
        s
        for s in filtered_signals
        if s.strength >= 7 or s.signal_type in ["strong_buy", "strong_sell"]
    ][:5]

    return SignalsListResponse(
        strong_signals=strong_signals,
        recent_signals=filtered_signals[:limit],
        total_signals=len(filtered_signals),
    )


@router.get("/signals/urgent", response_model=List[SignalResponse])
async def get_urgent_signals(
    current_user: dict = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    """
    Get only high-confidence strong buy/sell signals.

    Calls get_trading_signals as a plain Python function — every Query-bound
    parameter on the underlying handler must be passed explicitly here,
    otherwise Python falls back to the FastAPI ``Query(...)`` sentinel
    object as the default, which asyncpg cannot bind (DataError → 503).
    """
    result = await get_trading_signals(
        limit=50,
        signal_type=None,
        sector=None,
        risk_level=None,
        min_price=None,
        max_price=None,
        date_from=None,
        date_to=None,
        sort_by="strength-desc",
        search=None,
        min_confidence=None,
        current_user=current_user,
        db=db,
    )

    urgent = [
        s
        for s in result.recent_signals
        if s.signal_type in ["strong_buy", "strong_sell"]
        and s.confidence >= 0.75
        and s.strength >= 8
    ]

    return urgent[:10]
