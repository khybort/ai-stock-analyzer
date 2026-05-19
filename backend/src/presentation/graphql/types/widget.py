"""
GraphQL Widget Types
"""
from datetime import datetime
from enum import Enum
from typing import Any, Optional

import strawberry
from strawberry.scalars import JSON


class WidgetTypeEnum(str, Enum):
    """Widget type enum"""

    STOCK_PRICE = "stock_price"
    ANALYSIS_SUMMARY = "analysis_summary"
    RECOMMENDATIONS = "recommendations"
    PRICE_CHART = "price_chart"


# Convert to Strawberry enum
WidgetTypeEnum = strawberry.enum(WidgetTypeEnum)


@strawberry.type
class WidgetType:
    """Widget GraphQL type"""

    id: int
    user_id: int
    widget_type: WidgetTypeEnum
    title: str
    config: JSON
    position_x: int
    position_y: int
    width: int
    height: int
    created_at: datetime
    updated_at: Optional[datetime] = None
