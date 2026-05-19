"""Risk profile model: user's investment risk tolerance, goals, and AI assessment."""
from sqlalchemy import Boolean, Column, DateTime
from sqlalchemy import Enum as SQLEnum
from sqlalchemy import ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.sql import func

from src.domain.entities.risk_profile import (
    ExperienceLevel,
    InvestmentGoal,
    RiskTolerance,
    TimeHorizon,
)
from src.infrastructure.database.base import Base


class RiskProfileModel(Base):
    """User investment risk profile."""

    __tablename__ = "risk_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, unique=True, index=True)

    # Stored as VARCHAR (native_enum=False) so existing rows and string-based
    # input from API requests keep working without a Postgres ENUM migration.
    risk_tolerance = Column(SQLEnum(RiskTolerance, native_enum=False, length=50), nullable=False)
    investment_goal = Column(SQLEnum(InvestmentGoal, native_enum=False, length=50), nullable=False)
    time_horizon = Column(SQLEnum(TimeHorizon, native_enum=False, length=50), nullable=False)
    experience_level = Column(
        SQLEnum(ExperienceLevel, native_enum=False, length=50), nullable=False
    )

    annual_income = Column(Numeric(18, 2), nullable=True)
    net_worth = Column(Numeric(18, 2), nullable=True)
    liquid_assets = Column(Numeric(18, 2), nullable=True)
    monthly_savings = Column(Numeric(18, 2), nullable=True)

    preferred_sectors = Column(String(500), nullable=True)
    avoid_sectors = Column(String(500), nullable=True)
    esg_preference = Column(Boolean, nullable=False, default=False)
    dividend_preference = Column(Boolean, nullable=False, default=False)

    max_loss_tolerance = Column(Numeric(5, 2), nullable=True)
    volatility_comfort = Column(Integer, nullable=True)

    ai_risk_score = Column(Numeric(5, 2), nullable=True)
    ai_recommendation = Column(Text, nullable=True)
    ai_portfolio_suggestion = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    def __repr__(self):
        return f"<RiskProfileModel(user_id={self.user_id}, tolerance={self.risk_tolerance})>"
