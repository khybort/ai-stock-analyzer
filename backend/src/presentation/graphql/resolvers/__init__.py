"""
GraphQL Resolvers
"""
from .auth import AuthResolver
from .stock import StockResolver
from .analysis import AnalysisResolver
from .schedule import ScheduleResolver
from .widget import WidgetResolver
from .recommendation import RecommendationResolver
from .api_key import APIKeyResolver
from .dashboard import DashboardResolver
from .admin import AdminResolver
from .monitoring import MonitoringResolver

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

