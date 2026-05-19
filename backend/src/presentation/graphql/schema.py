"""
GraphQL Schema
Clean Architecture - Presentation Layer
"""
from typing import AsyncIterator, List, Optional

import strawberry
from strawberry.fastapi import GraphQLRouter
from strawberry.types import Info

from src.infrastructure.database.base import get_db
from src.presentation.graphql.inputs.admin import UpdateUserRoleInput
from src.presentation.graphql.inputs.analysis import (
    CreateAnalysisInput,
    CreateAnalysisWithProviderInput,
)
from src.presentation.graphql.inputs.api_key import CreateAPIKeyInput, UpdateAPIKeyInput
from src.presentation.graphql.inputs.auth import LoginInput, RefreshTokenInput, RegisterInput
from src.presentation.graphql.inputs.schedule import CreateScheduleInput, UpdateScheduleInput
from src.presentation.graphql.inputs.widget import CreateWidgetInput, UpdateWidgetInput
from src.presentation.graphql.resolvers.admin import AdminResolver
from src.presentation.graphql.resolvers.analysis import AnalysisResolver
from src.presentation.graphql.resolvers.api_key import APIKeyResolver
from src.presentation.graphql.resolvers.auth import AuthResolver
from src.presentation.graphql.resolvers.dashboard import DashboardResolver
from src.presentation.graphql.resolvers.monitoring import MonitoringResolver
from src.presentation.graphql.resolvers.recommendation import RecommendationResolver
from src.presentation.graphql.resolvers.schedule import ScheduleResolver
from src.presentation.graphql.resolvers.stock import StockResolver
from src.presentation.graphql.resolvers.widget import WidgetResolver
from src.presentation.graphql.types.analysis import AnalysisType
from src.presentation.graphql.types.api_key import APIKeyType
from src.presentation.graphql.types.auth import TokenResponse
from src.presentation.graphql.types.dashboard import DashboardSummaryType
from src.presentation.graphql.types.monitoring import LogEntryType, LogStatsType
from src.presentation.graphql.types.recommendation import RecommendationType
from src.presentation.graphql.types.schedule import ScheduleType
from src.presentation.graphql.types.stock import StockPriceType, StockType
from src.presentation.graphql.types.user import UserType
from src.presentation.graphql.types.widget import WidgetType

# Create resolver instances
auth_resolver = AuthResolver()
stock_resolver = StockResolver()
analysis_resolver = AnalysisResolver()
schedule_resolver = ScheduleResolver()
widget_resolver = WidgetResolver()
recommendation_resolver = RecommendationResolver()
api_key_resolver = APIKeyResolver()
dashboard_resolver = DashboardResolver()
admin_resolver = AdminResolver()
monitoring_resolver = MonitoringResolver()


@strawberry.type
class Query:
    """GraphQL Query root"""

    # Auth
    @strawberry.field
    async def me(self, info: Info) -> Optional[UserType]:
        return await auth_resolver.me(info)

    # Stocks
    @strawberry.field
    async def search_stocks(
        self, query: str, limit: Optional[int] = 10, info: Info = None
    ) -> List[StockType]:
        return await stock_resolver.search_stocks(query, limit, info)

    @strawberry.field
    async def stock(self, symbol: str, info: Info = None) -> Optional[StockType]:
        return await stock_resolver.get_stock(symbol, info)

    @strawberry.field
    async def stock_price(self, symbol: str, info: Info = None) -> Optional[StockPriceType]:
        return await stock_resolver.get_stock_price(symbol, info)

    @strawberry.field
    async def stock_history(
        self,
        symbol: str,
        period: Optional[str] = "1mo",
        interval: Optional[str] = "1d",
        info: Info = None,
    ) -> List[StockPriceType]:
        return await stock_resolver.get_stock_history(symbol, period, interval, info)

    @strawberry.field
    async def stock_detail(self, symbol: str, info: Info = None) -> Optional[StockType]:
        return await stock_resolver.get_stock_detail(symbol, info)

    # Analysis
    @strawberry.field
    async def analysis(self, id: int, info: Info = None) -> Optional[AnalysisType]:
        return await analysis_resolver.get_analysis(id, info)

    @strawberry.field
    async def analyses(
        self,
        stock_id: Optional[int] = None,
        limit: Optional[int] = 10,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[AnalysisType]:
        return await analysis_resolver.list_analyses(stock_id, limit, offset, info)

    # Schedules
    @strawberry.field
    async def schedule(self, id: int, info: Info = None) -> Optional[ScheduleType]:
        return await schedule_resolver.get_schedule(id, info)

    @strawberry.field
    async def schedules(
        self,
        status: Optional[str] = None,
        limit: Optional[int] = 10,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[ScheduleType]:
        return await schedule_resolver.list_schedules(status, limit, offset, info)

    # Widgets
    @strawberry.field
    async def widget(self, id: int, info: Info = None) -> Optional[WidgetType]:
        return await widget_resolver.get_widget(id, info)

    @strawberry.field
    async def widgets(
        self,
        widget_type: Optional[str] = None,
        limit: Optional[int] = 10,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[WidgetType]:
        return await widget_resolver.list_widgets(widget_type, limit, offset, info)

    # Recommendations
    @strawberry.field
    async def recommendations(
        self,
        stock_id: Optional[int] = None,
        min_score: Optional[float] = None,
        limit: Optional[int] = 10,
        info: Info = None,
    ) -> List[RecommendationType]:
        return await recommendation_resolver.list_recommendations(stock_id, min_score, limit, info)

    # Dashboard
    @strawberry.field
    async def dashboard_summary(self, info: Info = None) -> DashboardSummaryType:
        return await dashboard_resolver.get_dashboard_summary(info)

    @strawberry.field
    async def realtime_dashboard(self, info: Info = None) -> DashboardSummaryType:
        return await dashboard_resolver.get_realtime_dashboard(info)

    # API Keys
    @strawberry.field
    async def api_keys(self, info: Info = None) -> List[APIKeyType]:
        return await api_key_resolver.get_api_keys(info)

    # Admin (requires admin role)
    @strawberry.field
    async def users(
        self, limit: Optional[int] = 50, offset: Optional[int] = 0, info: Info = None
    ) -> List[UserType]:
        return await admin_resolver.list_users(limit, offset, info)

    # Monitoring (requires admin role)
    @strawberry.field
    async def logs(
        self,
        service: Optional[str] = None,
        level: Optional[str] = None,
        limit: Optional[int] = 100,
        hours: Optional[int] = 1,
        info: Info = None,
    ) -> List[LogEntryType]:
        return await monitoring_resolver.get_logs(service, level, limit, hours, info)

    @strawberry.field
    async def error_logs(
        self,
        service: Optional[str] = None,
        limit: Optional[int] = 100,
        hours: Optional[int] = 24,
        info: Info = None,
    ) -> List[LogEntryType]:
        return await monitoring_resolver.get_error_logs(service, limit, hours, info)

    @strawberry.field
    async def alert_logs(
        self,
        alert_name: Optional[str] = None,
        service: Optional[str] = None,
        limit: Optional[int] = 100,
        hours: Optional[int] = 24,
        info: Info = None,
    ) -> List[LogEntryType]:
        return await monitoring_resolver.get_alert_logs(alert_name, service, limit, hours, info)

    @strawberry.field
    async def log_stats(
        self, service: Optional[str] = None, hours: Optional[int] = 1, info: Info = None
    ) -> LogStatsType:
        return await monitoring_resolver.get_log_stats(service, hours, info)

    @strawberry.field
    async def services(self, info: Info = None) -> List[str]:
        return await monitoring_resolver.get_services(info)


@strawberry.type
class Mutation:
    """GraphQL Mutation root"""

    # Auth
    @strawberry.mutation
    async def register(self, input: RegisterInput, info: Info) -> UserType:
        return await auth_resolver.register(input, info)

    @strawberry.mutation
    async def login(self, input: LoginInput, info: Info) -> TokenResponse:
        return await auth_resolver.login(input, info)

    @strawberry.mutation
    async def refresh_token(self, input: RefreshTokenInput) -> TokenResponse:
        return await auth_resolver.refresh_token(input)

    # Analysis
    @strawberry.mutation
    async def create_analysis(self, input: CreateAnalysisInput, info: Info) -> AnalysisType:
        return await analysis_resolver.create_analysis(input, info)

    @strawberry.mutation
    async def create_analysis_with_provider(
        self, input: CreateAnalysisWithProviderInput, info: Info
    ) -> AnalysisType:
        return await analysis_resolver.create_analysis_with_provider(input, info)

    # Schedules
    @strawberry.mutation
    async def create_schedule(self, input: CreateScheduleInput, info: Info) -> ScheduleType:
        return await schedule_resolver.create_schedule(input, info)

    @strawberry.mutation
    async def update_schedule(
        self, id: int, input: UpdateScheduleInput, info: Info
    ) -> ScheduleType:
        return await schedule_resolver.update_schedule(id, input, info)

    @strawberry.mutation
    async def delete_schedule(self, id: int, info: Info) -> bool:
        return await schedule_resolver.delete_schedule(id, info)

    @strawberry.mutation
    async def toggle_schedule(self, id: int, info: Info) -> ScheduleType:
        return await schedule_resolver.toggle_schedule(id, info)

    # Widgets
    @strawberry.mutation
    async def create_widget(self, input: CreateWidgetInput, info: Info) -> WidgetType:
        return await widget_resolver.create_widget(input, info)

    @strawberry.mutation
    async def update_widget(self, id: int, input: UpdateWidgetInput, info: Info) -> WidgetType:
        return await widget_resolver.update_widget(id, input, info)

    @strawberry.mutation
    async def delete_widget(self, id: int, info: Info) -> bool:
        return await widget_resolver.delete_widget(id, info)

    # API Keys
    @strawberry.mutation
    async def create_api_key(self, input: CreateAPIKeyInput, info: Info) -> APIKeyType:
        return await api_key_resolver.create_api_key(input, info)

    @strawberry.mutation
    async def update_api_key(self, id: int, input: UpdateAPIKeyInput, info: Info) -> APIKeyType:
        return await api_key_resolver.update_api_key(id, input, info)

    @strawberry.mutation
    async def delete_api_key(self, id: int, info: Info) -> bool:
        return await api_key_resolver.delete_api_key(id, info)

    # Admin (requires admin role)
    @strawberry.mutation
    async def update_user_role(
        self, user_id: int, input: UpdateUserRoleInput, info: Info
    ) -> UserType:
        return await admin_resolver.update_user_role(user_id, input, info)


@strawberry.type
class Subscription:
    """GraphQL Subscription root"""

    # Real-time subscriptions
    @strawberry.subscription
    async def stock_price_updates(self, symbol: str, info: Info) -> AsyncIterator[StockPriceType]:
        async for update in stock_resolver.subscribe_stock_price(symbol, info):
            yield update

    @strawberry.subscription
    async def analysis_updates(self, analysis_id: int, info: Info) -> AsyncIterator[AnalysisType]:
        async for update in analysis_resolver.subscribe_analysis_updates(analysis_id, info):
            yield update

    @strawberry.subscription
    async def dashboard_updates(self, info: Info) -> AsyncIterator[DashboardSummaryType]:
        async for update in dashboard_resolver.subscribe_dashboard_updates(info):
            yield update


# Create schema
schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
    subscription=Subscription,
)


async def get_context(request) -> dict:
    """Get GraphQL context"""
    async for db in get_db():
        # Authenticate user
        from strawberry.types import Info

        from src.presentation.graphql.middleware.auth import authenticate_graphql_request

        # Create a mock info object for authentication
        class MockInfo:
            def __init__(self):
                self.context = {"request": request, "db": db}

        mock_info = MockInfo()
        current_user = await authenticate_graphql_request(mock_info)

        return {
            "db": db,
            "request": request,
            "current_user": current_user,
        }


def create_graphql_router() -> GraphQLRouter:
    """Create GraphQL router"""
    return GraphQLRouter(
        schema=schema,
        context_getter=get_context,
        path="/graphql",
    )
