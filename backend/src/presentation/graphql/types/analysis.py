"""
GraphQL Analysis Types
"""
from datetime import datetime
from typing import Optional, Any
from decimal import Decimal
import strawberry
from strawberry.scalars import JSON


from enum import Enum


class AnalysisTypeEnum(str, Enum):
    """Analysis type enum"""

    TECHNICAL = "technical"
    FUNDAMENTAL = "fundamental"
    SENTIMENT = "sentiment"
    COMPREHENSIVE = "comprehensive"


class AnalysisStatusEnum(str, Enum):
    """Analysis status enum"""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


# Convert to Strawberry enums
AnalysisTypeEnum = strawberry.enum(AnalysisTypeEnum)
AnalysisStatusEnum = strawberry.enum(AnalysisStatusEnum)


@strawberry.type
class AnalysisType:
    """Analysis GraphQL type"""

    id: int
    stock_id: int
    user_id: int
    analysis_type: AnalysisTypeEnum
    prompt: str
    result: Optional[JSON] = None
    confidence: Optional[Decimal] = None
    status: AnalysisStatusEnum
    provider: Optional[str] = None
    model_name: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
