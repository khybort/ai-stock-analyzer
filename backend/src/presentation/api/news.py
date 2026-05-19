"""News endpoints — surfaces fetched news articles + aggregate pulse."""
from datetime import datetime, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.value_objects.symbol import Symbol
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.news_repository import NewsRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.watchlist_repository import WatchlistRepository
from src.presentation.middleware.auth import get_current_user

router = APIRouter(prefix="/news", tags=["News"])


class NewsArticleResponse(BaseModel):
    id: int
    stock_id: int
    title: str
    url: str
    source: str
    published_at: str
    summary: Optional[str] = None
    sentiment: str
    sentiment_score: Optional[float] = None
    relevance_score: Optional[float] = None
    raw_provider: str

    class Config:
        from_attributes = True


class NewsPulseResponse(BaseModel):
    sentiment: str  # bullish | neutral | bearish
    score: float
    counts: dict
    total: int
    window_hours: int
    recent_articles: List[NewsArticleResponse]


@router.get("/stocks/{symbol}", response_model=List[NewsArticleResponse])
async def get_news_for_symbol(
    symbol: str,
    limit: int = Query(default=10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """Public — latest news for a given stock symbol."""
    try:
        sym = Symbol(symbol)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    stock_repo = StockRepository(db)
    news_repo = NewsRepository(db)

    stock = await stock_repo.get_by_symbol(sym)
    if not stock or stock.id is None:
        return []

    articles = await news_repo.get_by_stock_id(stock.id, limit=limit)
    return [
        NewsArticleResponse(
            id=a.id,
            stock_id=a.stock_id,
            title=a.title,
            url=a.url,
            source=a.source,
            published_at=a.published_at.isoformat(),
            summary=a.summary,
            sentiment=a.sentiment.value,
            sentiment_score=float(a.sentiment_score) if a.sentiment_score is not None else None,
            relevance_score=float(a.relevance_score) if a.relevance_score is not None else None,
            raw_provider=a.raw_provider,
        )
        for a in articles
    ]


@router.get("/recent", response_model=List[NewsArticleResponse])
async def get_recent_news(
    limit: int = Query(default=20, ge=1, le=100),
    hours: int = Query(default=24, ge=1, le=720),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Recent news across the authenticated user's watchlist."""
    watchlist_repo = WatchlistRepository(db)
    news_repo = NewsRepository(db)

    entries = await watchlist_repo.get_by_user_id(current_user["user_id"], limit=500)
    stock_ids = [e.stock_id for e in entries]
    since = datetime.utcnow() - timedelta(hours=hours)

    articles = await news_repo.get_for_stock_ids(stock_ids, limit=limit, since=since)
    return [
        NewsArticleResponse(
            id=a.id,
            stock_id=a.stock_id,
            title=a.title,
            url=a.url,
            source=a.source,
            published_at=a.published_at.isoformat(),
            summary=a.summary,
            sentiment=a.sentiment.value,
            sentiment_score=float(a.sentiment_score) if a.sentiment_score is not None else None,
            relevance_score=float(a.relevance_score) if a.relevance_score is not None else None,
            raw_provider=a.raw_provider,
        )
        for a in articles
    ]


@router.get("/pulse", response_model=NewsPulseResponse)
async def get_news_pulse(
    hours: int = Query(default=24, ge=1, le=168),
    preview_limit: int = Query(default=5, ge=0, le=20),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Aggregate news sentiment across the user's watchlist."""
    watchlist_repo = WatchlistRepository(db)
    news_repo = NewsRepository(db)

    entries = await watchlist_repo.get_by_user_id(current_user["user_id"], limit=500)
    stock_ids = [e.stock_id for e in entries]
    since = datetime.utcnow() - timedelta(hours=hours)

    counts = await news_repo.count_by_sentiment(stock_ids, since=since)
    total = sum(counts.values())
    if total == 0:
        sentiment = "neutral"
        score = 0.0
    else:
        score = (counts["positive"] - counts["negative"]) / total
        if score > 0.1:
            sentiment = "bullish"
        elif score < -0.1:
            sentiment = "bearish"
        else:
            sentiment = "neutral"

    preview = (
        await news_repo.get_for_stock_ids(stock_ids, limit=preview_limit, since=since)
        if preview_limit
        else []
    )

    return NewsPulseResponse(
        sentiment=sentiment,
        score=round(score, 3),
        counts=counts,
        total=total,
        window_hours=hours,
        recent_articles=[
            NewsArticleResponse(
                id=a.id,
                stock_id=a.stock_id,
                title=a.title,
                url=a.url,
                source=a.source,
                published_at=a.published_at.isoformat(),
                summary=a.summary,
                sentiment=a.sentiment.value,
                sentiment_score=float(a.sentiment_score) if a.sentiment_score is not None else None,
                relevance_score=float(a.relevance_score) if a.relevance_score is not None else None,
                raw_provider=a.raw_provider,
            )
            for a in preview
        ],
    )


class FetchNewsRequest(BaseModel):
    include_brave: bool = True


@router.post("/stocks/{symbol}/fetch", status_code=status.HTTP_202_ACCEPTED)
async def trigger_news_fetch(
    symbol: str,
    body: FetchNewsRequest = FetchNewsRequest(),
    current_user: dict = Depends(get_current_user),
):
    """User-triggered on-demand fetch. Uses Brave by default since the user
    is actively looking at this symbol and we want fresh long-tail content."""
    try:
        Symbol(symbol)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    from src.infrastructure.scheduler.tasks import fetch_news_for_symbol

    task = fetch_news_for_symbol.delay(symbol.upper(), include_brave=body.include_brave)
    return {"task_id": task.id, "symbol": symbol.upper(), "include_brave": body.include_brave}
