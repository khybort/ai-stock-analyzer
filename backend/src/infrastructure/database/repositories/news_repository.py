"""News article repository."""
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional

from sqlalchemy import and_, delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.entities.news import NewsArticle, NewsSentiment
from src.infrastructure.database.models.news import NewsArticleModel


class NewsRepository:
    """News article repository."""

    def __init__(self, session: AsyncSession):
        self._session = session

    def _to_entity(self, model: NewsArticleModel) -> NewsArticle:
        return NewsArticle(
            id=model.id,
            stock_id=model.stock_id,
            external_id=model.external_id,
            title=model.title,
            url=model.url,
            source=model.source,
            published_at=model.published_at,
            summary=model.summary,
            sentiment=NewsSentiment(model.sentiment),
            sentiment_score=Decimal(str(model.sentiment_score))
            if model.sentiment_score is not None
            else None,
            relevance_score=Decimal(str(model.relevance_score))
            if model.relevance_score is not None
            else None,
            raw_provider=model.raw_provider,
            fetched_at=model.fetched_at,
        )

    async def upsert(self, article: NewsArticle) -> NewsArticle:
        """Insert article or update existing one matched by (stock_id, external_id)."""
        stmt = pg_insert(NewsArticleModel).values(
            stock_id=article.stock_id,
            external_id=article.external_id,
            title=article.title,
            url=article.url,
            source=article.source,
            published_at=article.published_at,
            summary=article.summary,
            sentiment=article.sentiment.value,
            sentiment_score=article.sentiment_score,
            relevance_score=article.relevance_score,
            raw_provider=article.raw_provider,
            fetched_at=article.fetched_at,
        )
        stmt = stmt.on_conflict_do_update(
            constraint="uq_news_stock_external_id",
            set_={
                "title": stmt.excluded.title,
                "summary": stmt.excluded.summary,
                "sentiment": stmt.excluded.sentiment,
                "sentiment_score": stmt.excluded.sentiment_score,
                "relevance_score": stmt.excluded.relevance_score,
                "fetched_at": stmt.excluded.fetched_at,
            },
        ).returning(NewsArticleModel)

        result = await self._session.execute(stmt)
        await self._session.flush()
        model = result.scalar_one()
        return self._to_entity(model)

    async def get_by_stock_id(self, stock_id: int, limit: int = 10) -> List[NewsArticle]:
        result = await self._session.execute(
            select(NewsArticleModel)
            .where(NewsArticleModel.stock_id == stock_id)
            .order_by(NewsArticleModel.published_at.desc())
            .limit(limit)
        )
        return [self._to_entity(m) for m in result.scalars().all()]

    async def get_for_stock_ids(
        self,
        stock_ids: List[int],
        limit: int = 20,
        since: Optional[datetime] = None,
    ) -> List[NewsArticle]:
        if not stock_ids:
            return []
        conditions = [NewsArticleModel.stock_id.in_(stock_ids)]
        if since is not None:
            conditions.append(NewsArticleModel.published_at >= since)
        result = await self._session.execute(
            select(NewsArticleModel)
            .where(and_(*conditions))
            .order_by(NewsArticleModel.published_at.desc())
            .limit(limit)
        )
        return [self._to_entity(m) for m in result.scalars().all()]

    async def count_by_sentiment(
        self,
        stock_ids: List[int],
        since: Optional[datetime] = None,
    ) -> Dict[str, int]:
        """Aggregate sentiment counts across the given stocks since `since`."""
        if not stock_ids:
            return {"positive": 0, "neutral": 0, "negative": 0}
        conditions = [NewsArticleModel.stock_id.in_(stock_ids)]
        if since is not None:
            conditions.append(NewsArticleModel.published_at >= since)
        result = await self._session.execute(
            select(NewsArticleModel.sentiment, func.count(NewsArticleModel.id))
            .where(and_(*conditions))
            .group_by(NewsArticleModel.sentiment)
        )
        counts = {"positive": 0, "neutral": 0, "negative": 0}
        for sentiment, count in result.fetchall():
            counts[sentiment] = int(count)
        return counts

    async def delete_older_than(self, cutoff: datetime) -> int:
        """Housekeeping: drop articles older than the cutoff."""
        result = await self._session.execute(
            delete(NewsArticleModel).where(NewsArticleModel.published_at < cutoff)
        )
        await self._session.flush()
        return result.rowcount or 0
