"""LLM model database model"""
from sqlalchemy import JSON, Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Index, Integer, String, Text
from sqlalchemy.sql import func

from src.domain.entities.llm_model import ModelStatus, ModelType
from src.infrastructure.database.base import Base


class LLMModelModel(Base):
    """LLM model database model"""

    __tablename__ = "llm_models"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, unique=True)
    model_type = Column(SQLEnum(ModelType), nullable=False)
    version = Column(String(50), nullable=False)
    model_path = Column(String(500), nullable=False)
    status = Column(SQLEnum(ModelStatus), default=ModelStatus.TRAINING, nullable=False)
    model_metadata = Column(
        "metadata", JSON, nullable=True
    )  # Column name is "metadata" in DB, but Python attribute is "model_metadata"
    training_data_path = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    __table_args__ = (
        Index("idx_llm_model_status", "status"),
        Index("idx_llm_model_type", "model_type"),
    )

    def __repr__(self):
        return f"<LLMModelModel(id={self.id}, name={self.name}, version={self.version})>"
