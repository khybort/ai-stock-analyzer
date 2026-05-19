"""Analysis database model"""
from sqlalchemy import JSON, Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, Numeric, String, Text
from sqlalchemy.sql import func

from src.domain.entities.analysis import AnalysisStatus, AnalysisType
from src.infrastructure.database.base import Base


class AnalysisModel(Base):
    """Analysis database model"""

    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    analysis_type = Column(SQLEnum(AnalysisType), nullable=False)
    prompt = Column(Text, nullable=False)
    result = Column(JSON, nullable=True)
    confidence = Column(Numeric(5, 2), nullable=True)
    status = Column(SQLEnum(AnalysisStatus), default=AnalysisStatus.PENDING, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("idx_analysis_stock_user", "stock_id", "user_id"),
        Index("idx_analysis_status", "status"),
        Index("idx_analysis_created", "created_at"),
    )

    def __repr__(self):
        return f"<AnalysisModel(id={self.id}, stock_id={self.stock_id}, type={self.analysis_type})>"
