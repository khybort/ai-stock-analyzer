"""News article database model."""
from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.sql import func

from src.infrastructure.database.base import Base


class NewsArticleModel(Base):
    __tablename__ = "news_articles"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(
        Integer, ForeignKey("stocks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    external_id = Column(String(512), nullable=False)
    title = Column(String(512), nullable=False)
    url = Column(String(1024), nullable=False)
    source = Column(String(128), nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=False, index=True)
    summary = Column(Text, nullable=True)
    sentiment = Column(String(16), nullable=False, default="neutral")
    sentiment_score = Column(Numeric(5, 4), nullable=True)
    relevance_score = Column(Numeric(5, 4), nullable=True)
    raw_provider = Column(String(32), nullable=False, default="unknown")
    fetched_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("stock_id", "external_id", name="uq_news_stock_external_id"),
        Index("idx_news_stock_published", "stock_id", "published_at"),
        Index("idx_news_published", "published_at"),
    )

    def __repr__(self):
        return f"<NewsArticleModel(id={self.id}, stock_id={self.stock_id}, source={self.source})>"
