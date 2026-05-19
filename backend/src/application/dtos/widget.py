"""Widget DTOs"""
from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class CreateWidgetRequest(BaseModel):
    """Create widget request"""

    widget_type: str = Field(
        ...,
        pattern="^(stock_price|analysis_summary|recommendations|portfolio_summary|market_trends|custom_chart)$",
    )
    config: Dict[str, Any] = Field(default_factory=dict)
    position: int = Field(default=0, ge=0)


class UpdateWidgetRequest(BaseModel):
    """Update widget request"""

    config: Optional[Dict[str, Any]] = None
    position: Optional[int] = Field(None, ge=0)


class WidgetResponse(BaseModel):
    """Widget response"""

    id: int
    user_id: int
    widget_type: str
    config: Dict[str, Any]
    position: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class WidgetDataResponse(BaseModel):
    """Widget data response"""

    widget_id: int
    data: Dict[str, Any]
    updated_at: datetime


class WidgetListResponse(BaseModel):
    """Widget list response"""

    widgets: list[WidgetResponse]
    total: int
