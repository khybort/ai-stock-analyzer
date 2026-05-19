"""User API key database model"""
from sqlalchemy import Boolean, Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.sql import func

from src.domain.entities.user_api_key import LLMProvider
from src.infrastructure.database.base import Base


class UserAPIKeyModel(Base):
    """User API key database model"""

    __tablename__ = "user_api_keys"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    provider = Column(SQLEnum(LLMProvider), nullable=False)
    api_key = Column(String(500), nullable=False)  # Encrypted
    is_active = Column(Boolean, default=True, nullable=False)
    model_name = Column(String(100), nullable=True)  # Model name (e.g., gemini-1.5-flash)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        Index("idx_user_api_key_user_provider", "user_id", "provider"),
        Index("idx_user_api_key_active", "user_id", "is_active"),
    )

    def __repr__(self):
        return f"<UserAPIKeyModel(id={self.id}, user_id={self.user_id}, provider={self.provider})>"
