"""Recommendation DTOs"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal


class RecommendationResponse(BaseModel):
    """Recommendation response"""
    id: int
    stock_id: int
    stock_symbol: Optional[str] = None
    stock_name: Optional[str] = None
    recommendation_type: str
    score: Decimal
    reasoning: str
    confidence: Decimal
    created_at: datetime
    
    class Config:
        from_attributes = True


class RecommendationListResponse(BaseModel):
    """Recommendation list response"""
    recommendations: list[RecommendationResponse]
    total: int
    page: int
    page_size: int


class RecommendationSummaryResponse(BaseModel):
    """Recommendation summary response"""
    total_recommendations: int
    buy_count: int
    sell_count: int
    hold_count: int
    average_score: Optional[Decimal] = None
    top_recommendations: list[RecommendationResponse]

