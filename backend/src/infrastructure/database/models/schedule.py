"""Schedule database model"""
from sqlalchemy import Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.sql import func

from src.domain.entities.schedule import ScheduleFrequency, ScheduleStatus
from src.infrastructure.database.base import Base


class ScheduleModel(Base):
    """Schedule database model"""

    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    stock_id = Column(Integer, ForeignKey("stocks.id"), nullable=False, index=True)
    analysis_type = Column(String(50), nullable=False)
    frequency = Column(SQLEnum(ScheduleFrequency), nullable=False)
    next_run = Column(DateTime(timezone=True), nullable=False, index=True)
    last_run = Column(DateTime(timezone=True), nullable=True)
    status = Column(SQLEnum(ScheduleStatus), default=ScheduleStatus.ACTIVE, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    __table_args__ = (
        Index("idx_schedule_user_stock", "user_id", "stock_id"),
        Index("idx_schedule_status_next", "status", "next_run"),
        Index("idx_schedule_due", "next_run", "status"),
    )

    def __repr__(self):
        return f"<ScheduleModel(id={self.id}, user_id={self.user_id}, stock_id={self.stock_id})>"
