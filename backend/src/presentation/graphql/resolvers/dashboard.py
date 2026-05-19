"""
GraphQL Dashboard Resolvers
"""
from typing import AsyncIterator, List, Optional

import strawberry
from strawberry.types import Info

from src.domain.entities.analysis import AnalysisStatus
from src.domain.entities.schedule import ScheduleStatus
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.watchlist_repository import WatchlistRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.presentation.graphql.middleware.auth import authenticate_graphql_request
from src.presentation.graphql.types.analysis import (
    AnalysisStatusEnum,
    AnalysisType,
    AnalysisTypeEnum,
)
from src.presentation.graphql.types.dashboard import DashboardSummaryType
from src.presentation.graphql.types.recommendation import RecommendationType
from src.presentation.graphql.types.stock import StockType
from src.presentation.graphql.types.widget import WidgetType, WidgetTypeEnum


@strawberry.type
class DashboardResolver:
    """Dashboard GraphQL resolver"""

    @strawberry.field
    async def get_dashboard_summary(
        self,
        info: Info = None,
    ) -> DashboardSummaryType:
        """Get dashboard summary"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")

        db = info.context["db"]
        user_id = current_user["user_id"]

        widget_repo = WidgetRepository(db)
        analysis_repo = AnalysisRepository(db)
        schedule_repo = ScheduleRepository(db)
        recommendation_repo = RecommendationRepository(db)
        watchlist_repo = WatchlistRepository(db)
        stock_repo = StockRepository(db)

        # Get widget count
        widgets = await widget_repo.get_by_user_id(user_id)
        total_widgets = len(widgets)

        # Get analysis counts
        all_analyses = await analysis_repo.get_by_user_id(user_id, limit=1000, offset=0)
        total_analyses = len(all_analyses)

        # Get active schedules
        schedules = await schedule_repo.get_by_user_id(user_id, ScheduleStatus.ACTIVE)
        active_schedules = len(schedules)

        # Get recent analyses
        recent_analyses = [
            AnalysisType(
                id=a.id,
                stock_id=a.stock_id,
                user_id=a.user_id,
                analysis_type=AnalysisTypeEnum(a.analysis_type.value),
                prompt=a.prompt,
                result=a.result,
                confidence=a.confidence,
                status=AnalysisStatusEnum(a.status.value),
                provider=getattr(a, "provider", None),
                model_name=getattr(a, "model_name", None),
                created_at=a.created_at,
                completed_at=a.completed_at,
            )
            for a in all_analyses[:10]
        ]

        # Get top recommendations
        recommendations = await recommendation_repo.get_top_recommendations(user_id, limit=5)
        top_recommendations = [
            RecommendationType(
                id=r.id,
                stock_id=r.stock_id,
                user_id=r.user_id,
                recommendation=r.recommendation_type.value
                if hasattr(r, "recommendation_type")
                else str(r.recommendation),
                confidence=r.confidence,
                reasoning=r.reasoning,
                created_at=r.created_at,
            )
            for r in recommendations
        ]

        # Get watchlist stocks
        watchlist_entries = await watchlist_repo.get_by_user_id(user_id, limit=10)
        watchlist_stocks = []
        for entry in watchlist_entries:
            stock = await stock_repo.get_by_id(entry.stock_id)
            if stock:
                watchlist_stocks.append(
                    StockType(
                        id=stock.id,
                        symbol=stock.symbol,
                        name=stock.name,
                        exchange=stock.exchange,
                        sector=stock.sector,
                        industry=stock.industry,
                    )
                )

        return DashboardSummaryType(
            total_analyses=total_analyses,
            active_schedules=active_schedules,
            total_widgets=total_widgets,
            recent_analyses=recent_analyses,
            top_recommendations=top_recommendations,
            watchlist_stocks=watchlist_stocks if watchlist_stocks else None,
            widgets=None,  # Optional: include widgets if needed
        )

    @strawberry.field
    async def get_realtime_dashboard(
        self,
        info: Info = None,
    ) -> DashboardSummaryType:
        """Get real-time dashboard data"""
        # For now, same as dashboard summary
        # In production, this would include real-time updates
        return await self.get_dashboard_summary(info)

    @strawberry.subscription
    async def subscribe_dashboard_updates(
        self,
        info: Info = None,
    ) -> AsyncIterator[DashboardSummaryType]:
        """Subscribe to dashboard real-time updates"""
        # This will be implemented with WebSocket/SSE
        # For now, return a placeholder
        yield None
