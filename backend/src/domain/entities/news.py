"""News article entity — surfaced on stock detail pages and dashboard signals."""
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Optional


class NewsSentiment(str, Enum):
    POSITIVE = "positive"
    NEUTRAL = "neutral"
    NEGATIVE = "negative"


def sentiment_from_score(score: Optional[float]) -> NewsSentiment:
    """Map a numeric sentiment (-1..1) to a categorical bucket."""
    if score is None:
        return NewsSentiment.NEUTRAL
    if score >= 0.15:
        return NewsSentiment.POSITIVE
    if score <= -0.15:
        return NewsSentiment.NEGATIVE
    return NewsSentiment.NEUTRAL


class NewsArticle:
    """News article tied to a stock symbol."""

    def __init__(
        self,
        id: Optional[int],
        stock_id: int,
        external_id: str,
        title: str,
        url: str,
        source: str,
        published_at: datetime,
        summary: Optional[str] = None,
        sentiment: NewsSentiment = NewsSentiment.NEUTRAL,
        sentiment_score: Optional[Decimal] = None,
        relevance_score: Optional[Decimal] = None,
        raw_provider: str = "unknown",
        fetched_at: Optional[datetime] = None,
    ):
        self.id = id
        self.stock_id = stock_id
        self.external_id = external_id
        self.title = title
        self.url = url
        self.source = source
        self.published_at = published_at
        self.summary = summary
        self.sentiment = sentiment
        self.sentiment_score = sentiment_score
        self.relevance_score = relevance_score
        self.raw_provider = raw_provider
        self.fetched_at = fetched_at or datetime.utcnow()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "stock_id": self.stock_id,
            "external_id": self.external_id,
            "title": self.title,
            "url": self.url,
            "source": self.source,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "summary": self.summary,
            "sentiment": self.sentiment.value,
            "sentiment_score": float(self.sentiment_score)
            if self.sentiment_score is not None
            else None,
            "relevance_score": float(self.relevance_score)
            if self.relevance_score is not None
            else None,
            "raw_provider": self.raw_provider,
            "fetched_at": self.fetched_at.isoformat() if self.fetched_at else None,
        }
