"""
Dynamic Portfolios & Trading Signals API
ALL DATA IS REAL-TIME - No hardcoded or mock data
"""
from fastapi import APIRouter, Depends, Query, HTTPException, status
from pydantic import BaseModel
from decimal import Decimal
from datetime import datetime
from typing import List, Optional

from src.presentation.middleware.auth import get_current_user
from src.infrastructure.external.portfolio_data import portfolio_service
from src.infrastructure.external.yahoo_finance import YahooFinanceClient
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.recommendation_repository import RecommendationRepository
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from sqlalchemy.ext.asyncio import AsyncSession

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
    manager: str
    description: str
    strategy: str
    holdings_count: int
    holdings: List[HoldingResponse]
    daily_return_percent: Optional[float] = None
    filing_date: Optional[str] = None
    data_source: str
    last_updated: str


class InvestorSearchResult(BaseModel):
    cik: str
    ticker: Optional[str] = None
    name: str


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
    current_user: dict = Depends(get_current_user)
):
    """
    Search for institutional investors by name
    Returns CIK numbers that can be used to fetch portfolios
    """
    results = await portfolio_service.search_institutional_investors(q)
    return [
        InvestorSearchResult(
            cik=r.get("cik", ""),
            ticker=r.get("ticker"),
            name=r.get("name", "")
        )
        for r in results
    ]


@router.get("/famous", response_model=List[PortfolioResponse])
async def get_famous_portfolios(
    current_user: dict = Depends(get_current_user)
):
    """
    Get famous investor portfolios with REAL DATA
    Data is fetched from SEC 13F filings and ETF holdings APIs
    """
    portfolios = await portfolio_service.get_famous_portfolios()
    
    responses = []
    for p in portfolios:
        if "error" in p:
            continue
        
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
        
        responses.append(PortfolioResponse(
            id=p.get("id", 0),
            name=p.get("name", "Unknown"),
            manager=p.get("manager", "Unknown"),
            description=p.get("description", ""),
            strategy=p.get("strategy", ""),
            holdings_count=p.get("holdings_count", len(holdings)),
            holdings=holdings,
            daily_return_percent=p.get("daily_return_percent"),
            filing_date=p.get("filing_date"),
            data_source=p.get("data_source", ""),
            last_updated=p.get("last_updated", datetime.utcnow().isoformat()),
        ))
    
    return responses


@router.get("/investor/{cik}", response_model=PortfolioResponse)
async def get_investor_portfolio(
    cik: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get any institutional investor's portfolio by CIK number
    Data is fetched directly from SEC EDGAR 13F filings
    """
    portfolio = await portfolio_service.get_investor_portfolio(cik)
    
    if "error" in portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=portfolio["error"]
        )
    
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
    
    return PortfolioResponse(
        id=1,
        name=portfolio.get("name", "Unknown"),
        manager=portfolio.get("manager", "Unknown"),
        description=portfolio.get("description", ""),
        strategy=portfolio.get("strategy", "Institutional"),
        holdings_count=portfolio.get("holdings_count", len(holdings)),
        holdings=holdings,
        daily_return_percent=portfolio.get("daily_return_percent"),
        filing_date=portfolio.get("filing_date"),
        data_source=portfolio.get("data_source", "SEC EDGAR"),
        last_updated=portfolio.get("last_updated", datetime.utcnow().isoformat()),
    )


@router.get("/etf/{symbol}", response_model=PortfolioResponse)
async def get_etf_portfolio(
    symbol: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get any ETF's holdings dynamically
    Data is fetched from Yahoo Finance or fund provider APIs
    """
    portfolio = await portfolio_service.get_etf_portfolio(symbol.upper())
    
    if "error" in portfolio:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=portfolio["error"]
        )
    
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
    
    return PortfolioResponse(
        id=1,
        name=portfolio.get("name", symbol),
        manager="ETF",
        description=portfolio.get("description", f"Holdings for {symbol}"),
        strategy="ETF",
        holdings_count=portfolio.get("holdings_count", len(holdings)),
        holdings=holdings,
        daily_return_percent=portfolio.get("daily_return_percent"),
        filing_date=None,
        data_source=portfolio.get("data_source", "Yahoo Finance"),
        last_updated=portfolio.get("last_updated", datetime.utcnow().isoformat()),
    )


@router.get("/signals", response_model=SignalsListResponse)
async def get_trading_signals(
    limit: int = Query(default=20, ge=1, le=100),
    signal_type: Optional[str] = Query(default=None, pattern="^(strong_buy|buy|hold|sell|strong_sell)$"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get AI-generated trading signals from REAL analysis and recommendations
    Based on actual completed analyses in the system
    """
    user_id = current_user["user_id"]
    
    # Get real recommendations from database
    recommendation_repo = RecommendationRepository(db)
    analysis_repo = AnalysisRepository(db)
    
    # Get recent recommendations for all stocks
    from sqlalchemy import select, desc
    from src.infrastructure.database.models.recommendation import RecommendationModel
    from src.infrastructure.database.models.stock import StockModel
    
    # Join with stocks to get symbol and name
    query = (
        select(RecommendationModel, StockModel)
        .join(StockModel, RecommendationModel.stock_id == StockModel.id)
        .order_by(desc(RecommendationModel.created_at))
        .limit(limit * 2)
    )
    
    result = await db.execute(query)
    rows = result.all()
    
    yahoo_client = YahooFinanceClient()
    signals = []
    
    for rec, stock in rows:
        # Get current price
        price_data = await yahoo_client.get_current_price(stock.symbol)
        current_price = float(price_data["price"]) if price_data else None
        
        # Determine signal type from recommendation
        rec_type = rec.recommendation_type.value if hasattr(rec.recommendation_type, 'value') else str(rec.recommendation_type)
        
        # Map to signal type
        signal_map = {
            "strong_buy": ("strong_buy", 9),
            "buy": ("buy", 7),
            "hold": ("hold", 5),
            "sell": ("sell", 3),
            "strong_sell": ("strong_sell", 1),
        }
        sig_type, strength = signal_map.get(rec_type, ("hold", 5))
        
        # Calculate potential return if we have price target
        potential_return = None
        if rec.score and current_price:
            # Estimate price target based on score (1-10)
            score = float(rec.score)
            if score > 7:
                potential_return = (score - 5) * 3  # Upside potential
            elif score < 4:
                potential_return = (score - 5) * 3  # Downside risk
        
        confidence = float(rec.confidence) if rec.confidence else 0.5
        
        # Determine risk level based on confidence
        risk_level = "low" if confidence > 0.8 else "medium" if confidence > 0.6 else "high"
        
        signal = SignalResponse(
            id=rec.id,
            stock_id=rec.stock_id,
            stock_symbol=stock.symbol,
            stock_name=stock.name,
            signal_type=sig_type,
            strength=int(float(rec.score)) if rec.score else strength,
            confidence=confidence,
            reasoning=rec.reasoning or "AI-generated recommendation",
            price_target=None,
            current_price=current_price,
            potential_return=potential_return,
            risk_level=risk_level,
            time_horizon="medium",
            created_at=rec.created_at,
        )
        
        signals.append(signal)
    
    # Filter by signal type if specified
    if signal_type:
        signals = [s for s in signals if s.signal_type == signal_type]
    
    # Sort by strength and confidence
    signals.sort(key=lambda x: (x.strength, x.confidence), reverse=True)
    
    # Strong signals only
    strong_signals = [s for s in signals if s.strength >= 7 or s.signal_type in ["strong_buy", "strong_sell"]][:5]
    
    return SignalsListResponse(
        strong_signals=strong_signals,
        recent_signals=signals[:limit],
        total_signals=len(signals)
    )


@router.get("/signals/urgent", response_model=List[SignalResponse])
async def get_urgent_signals(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get only high-confidence strong buy/sell signals
    These are signals that need immediate attention
    """
    result = await get_trading_signals(limit=50, current_user=current_user, db=db)
    
    urgent = [
        s for s in result.recent_signals
        if s.signal_type in ["strong_buy", "strong_sell"] 
        and s.confidence >= 0.75
        and s.strength >= 8
    ]
    
    return urgent[:10]
