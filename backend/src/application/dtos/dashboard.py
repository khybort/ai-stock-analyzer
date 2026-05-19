"""Dashboard DTOs"""
from decimal import Decimal
from typing import Any, Dict, Optional

from pydantic import BaseModel

from src.application.dtos.recommendation import RecommendationResponse


class DashboardSummaryResponse(BaseModel):
    """Dashboard summary response"""

    total_watched_stocks: int
    total_analyses: int
    pending_analyses: int
    active_schedules: int
    latest_recommendations: list[RecommendationResponse]


class DashboardStatsResponse(BaseModel):
    """Dashboard statistics response"""

    total_stocks: int
    total_analyses: int
    analyses_today: int
    average_confidence: Optional[Decimal] = None
    top_performing_stocks: list[Dict[str, Any]]
    recent_activity: list[Dict[str, Any]]


class MarketTrendsResponse(BaseModel):
    """Market trends response"""

    overall_sentiment: str
    trending_stocks: list[Dict[str, Any]]
    market_indicators: Dict[str, Any]
    sector_performance: Dict[str, Decimal]
