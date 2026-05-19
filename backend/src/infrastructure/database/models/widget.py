"""Widget database model"""
from sqlalchemy import JSON, Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.sql import func

from src.domain.entities.widget import WidgetType
from src.infrastructure.database.base import Base


class WidgetModel(Base):
    """Widget database model"""

    __tablename__ = "widgets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    widget_type = Column(SQLEnum(WidgetType), nullable=False)
    config = Column(JSON, nullable=False, default=dict)
    position = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        Index("idx_widget_user_position", "user_id", "position"),
        Index("idx_widget_user_type", "user_id", "widget_type"),
    )

    def __repr__(self):
        return f"<WidgetModel(id={self.id}, user_id={self.user_id}, type={self.widget_type})>"
