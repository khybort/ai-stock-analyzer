"""Analysis DTOs"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
from decimal import Decimal


class CreateAnalysisRequest(BaseModel):
    """Create analysis request"""
    stock_id: int
    analysis_type: str = Field(..., pattern="^(technical|fundamental|sentiment|comprehensive)$")
    custom_prompt: Optional[str] = Field(None, max_length=2000)


class AnalysisResponse(BaseModel):
    """Analysis response"""
    id: int
    stock_id: int
    user_id: int
    analysis_type: str
    status: str
    result: Optional[Dict[str, Any]] = None
    confidence: Optional[Decimal] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class AnalysisListResponse(BaseModel):
    """Analysis list response"""
    analyses: list[AnalysisResponse]
    total: int
    page: int
    page_size: int


class AnalysisMetricsResponse(BaseModel):
    """Analysis metrics response"""
    total_analyses: int
    completed_analyses: int
    failed_analyses: int
    average_confidence: Optional[Decimal] = None
    analyses_by_type: Dict[str, int]

