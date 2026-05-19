"""Watchlist database model"""
from sqlalchemy import Column, DateTime, ForeignKey, Index, Integer, UniqueConstraint
from sqlalchemy.sql import func

from src.infrastructure.database.base import Base


class WatchlistModel(Base):
    """Watchlist database model"""

    __tablename__ = "watchlists"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        UniqueConstraint("user_id", "stock_id", name="uq_watchlist_user_stock"),
        Index("idx_watchlist_user", "user_id"),
        Index("idx_watchlist_stock", "stock_id"),
        Index("idx_watchlist_created", "created_at"),
    )

    def __repr__(self):
        return f"<WatchlistModel(id={self.id}, user_id={self.user_id}, stock_id={self.stock_id})>"
