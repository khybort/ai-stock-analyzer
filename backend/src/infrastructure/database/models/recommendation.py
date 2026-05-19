"""Recommendation database model"""
from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.sql import func

from src.domain.entities.recommendation import RecommendationType
from src.infrastructure.database.base import Base


class RecommendationModel(Base):
    """Recommendation database model"""

    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    recommendation_type = Column(SQLEnum(RecommendationType), nullable=False)
    score = Column(Numeric(5, 2), nullable=False)
    reasoning = Column(Text, nullable=False)
    confidence = Column(Numeric(5, 2), nullable=False)
    created_at = Column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )

    __table_args__ = (
        Index("idx_recommendation_stock_user", "stock_id", "user_id"),
        Index("idx_recommendation_type", "recommendation_type"),
        Index("idx_recommendation_score", "score"),
        Index("idx_recommendation_created", "created_at"),
    )

    def __repr__(self):
        return f"<RecommendationModel(id={self.id}, stock_id={self.stock_id}, type={self.recommendation_type})>"
