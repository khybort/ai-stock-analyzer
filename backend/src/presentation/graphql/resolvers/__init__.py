"""
GraphQL Resolvers
"""
from .admin import AdminResolver
from .analysis import AnalysisResolver
from .api_key import APIKeyResolver
from .auth import AuthResolver
from .dashboard import DashboardResolver
from .monitoring import MonitoringResolver
from .recommendation import RecommendationResolver
from .schedule import ScheduleResolver
from .stock import StockResolver
from .widget import WidgetResolver

__all__ = [
    "AuthResolver",
    "StockResolver",
    "AnalysisResolver",
    "ScheduleResolver",
    "WidgetResolver",
    "RecommendationResolver",
    "APIKeyResolver",
    "DashboardResolver",
    "AdminResolver",
    "MonitoringResolver",
]
