"""Stock detail DTOs"""
from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel

from src.application.dtos.analysis import AnalysisResponse
from src.application.dtos.recommendation import RecommendationResponse
from src.application.dtos.stock import StockPriceResponse, StockResponse


class AutomationStatus(BaseModel):
    """Status of background automation tasks"""

    auto_analysis_started: bool = False
    analysis_pending: bool = False
    message: Optional[str] = None


class StockDetailResponse(BaseModel):
    """Complete stock detail with real-time data, analysis, and recommendation"""

    stock: StockResponse
    current_price: Optional[StockPriceResponse] = None  # May be None if price data unavailable
    price_change_24h: Optional[Decimal] = None
    price_change_percent_24h: Optional[Decimal] = None
    latest_analysis: Optional[AnalysisResponse] = None
    latest_recommendation: Optional[RecommendationResponse] = None
    all_analyses: List[AnalysisResponse] = []
    all_recommendations: List[RecommendationResponse] = []
    historical_prices: List[Dict[str, Any]] = []
    market_data: Optional[Dict[str, Any]] = None
    updated_at: datetime
    automation_status: Optional[AutomationStatus] = None


class StockSearchDetailRequest(BaseModel):
    """Stock search with detail request"""

    symbol: str
    include_analysis: bool = True
    include_recommendation: bool = True
    include_history: bool = True
    history_period: str = "1mo"  # 1d, 5d, 1mo, 3mo, 6mo, 1y
