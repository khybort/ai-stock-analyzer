"""
GraphQL Dashboard Types
"""
from typing import List, Optional

import strawberry

from .analysis import AnalysisType
from .recommendation import RecommendationType
from .stock import StockType
from .widget import WidgetType


@strawberry.type
class DashboardSummaryType:
    """Dashboard summary GraphQL type"""

    total_analyses: int
    active_schedules: int
    total_widgets: int
    recent_analyses: List[AnalysisType]
    top_recommendations: List[RecommendationType]
    watchlist_stocks: Optional[List[StockType]] = None
    widgets: Optional[List[WidgetType]] = None
