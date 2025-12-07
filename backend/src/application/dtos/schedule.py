"""Schedule DTOs"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class CreateScheduleRequest(BaseModel):
    """Create schedule request"""
    stock_id: int
    analysis_type: str = Field(..., pattern="^(technical|fundamental|sentiment|comprehensive)$")
    frequency: str = Field(..., pattern="^(hourly|daily|weekly|monthly|custom)$")
    next_run: Optional[datetime] = None
    custom_cron: Optional[str] = None  # For custom frequency


class UpdateScheduleRequest(BaseModel):
    """Update schedule request"""
    frequency: Optional[str] = Field(None, pattern="^(hourly|daily|weekly|monthly|custom)$")
    next_run: Optional[datetime] = None
    status: Optional[str] = Field(None, pattern="^(active|paused|cancelled)$")
    custom_cron: Optional[str] = None


class ScheduleResponse(BaseModel):
    """Schedule response"""
    id: int
    user_id: int
    stock_id: int
    analysis_type: str
    frequency: str
    next_run: datetime
    last_run: Optional[datetime] = None
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class ScheduleListResponse(BaseModel):
    """Schedule list response"""
    schedules: list[ScheduleResponse]
    total: int

