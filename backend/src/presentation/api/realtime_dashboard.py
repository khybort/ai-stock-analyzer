"""Real-time dashboard endpoints"""
import asyncio
import json

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from src.config import settings
from src.infrastructure.database.base import AsyncSessionLocal, get_db
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.watchlist_repository import WatchlistRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.infrastructure.services.dashboard_realtime_service import DashboardRealtimeService
from src.infrastructure.services.real_time_stock_service import real_time_stock_service
from src.infrastructure.services.widget_data_service import WidgetDataService
from src.presentation.middleware.auth import get_current_user
from src.presentation.websocket.manager import manager

router = APIRouter()


@router.get("/realtime")
async def get_realtime_dashboard(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get real-time dashboard data"""
    user_id = current_user["user_id"]

    analysis_repo = AnalysisRepository(db)
    recommendation_repo = RecommendationRepository(db)
    schedule_repo = ScheduleRepository(db)
    widget_repo = WidgetRepository(db)
    stock_repo = StockRepository(db)
    watchlist_repo = WatchlistRepository(db)
    widget_data_service = WidgetDataService(
        stock_repository=stock_repo,
        analysis_repository=analysis_repo,
        recommendation_repository=recommendation_repo,
    )

    dashboard_service = DashboardRealtimeService(
        analysis_repository=analysis_repo,
        recommendation_repository=recommendation_repo,
        schedule_repository=schedule_repo,
        widget_repository=widget_repo,
        stock_repository=stock_repo,
        widget_data_service=widget_data_service,
        watchlist_repository=watchlist_repo,
    )

    data = await dashboard_service.get_realtime_dashboard_data(user_id)

    # Start tracking stocks for this user
    symbols = [s["symbol"] for s in data.get("watched_stocks", [])]
    if symbols:
        await real_time_stock_service.start_tracking(symbols)

    return data


@router.websocket("/realtime/stream")
async def realtime_dashboard_stream(websocket: WebSocket, token: str = None):
    """Real-time dashboard data stream via WebSocket"""
    if not token:
        await websocket.close(code=1008, reason="Token required")
        return

    try:
        # Verify token
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id = payload.get("sub")

        if not user_id:
            await websocket.close(code=1008, reason="Invalid token")
            return

        # Connect
        await manager.connect(websocket, user_id)

        # Get initial dashboard data
        from src.infrastructure.database.base import AsyncSessionLocal
        from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
        from src.infrastructure.database.repositories.recommendation_repository import (
            RecommendationRepository,
        )
        from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
        from src.infrastructure.database.repositories.stock_repository import StockRepository
        from src.infrastructure.database.repositories.watchlist_repository import (
            WatchlistRepository,
        )
        from src.infrastructure.database.repositories.widget_repository import WidgetRepository
        from src.infrastructure.services.dashboard_realtime_service import DashboardRealtimeService
        from src.infrastructure.services.widget_data_service import WidgetDataService

        async with AsyncSessionLocal() as session:
            analysis_repo = AnalysisRepository(session)
            recommendation_repo = RecommendationRepository(session)
            schedule_repo = ScheduleRepository(session)
            widget_repo = WidgetRepository(session)
            stock_repo = StockRepository(session)
            watchlist_repo = WatchlistRepository(session)
            widget_data_service = WidgetDataService(
                stock_repository=stock_repo,
                analysis_repository=analysis_repo,
                recommendation_repository=recommendation_repo,
            )

            dashboard_service = DashboardRealtimeService(
                analysis_repository=analysis_repo,
                recommendation_repository=recommendation_repo,
                schedule_repository=schedule_repo,
                widget_repository=widget_repo,
                stock_repository=stock_repo,
                widget_data_service=widget_data_service,
                watchlist_repository=watchlist_repo,
            )

            # Send initial data
            initial_data = await dashboard_service.get_realtime_dashboard_data(user_id)
            await websocket.send_json(
                {
                    "type": "dashboard_data",
                    "data": initial_data,
                }
            )

            # Start tracking stocks
            symbols = [s["symbol"] for s in initial_data.get("watched_stocks", [])]
            if symbols:
                await real_time_stock_service.start_tracking(symbols)

        # Keep connection alive and send updates
        while True:
            try:
                # Wait for client message or timeout
                try:
                    data = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                    # Handle client messages if needed
                except asyncio.TimeoutError:
                    # Send periodic update
                    async with AsyncSessionLocal() as session:
                        analysis_repo = AnalysisRepository(session)
                        recommendation_repo = RecommendationRepository(session)
                        schedule_repo = ScheduleRepository(session)
                        widget_repo = WidgetRepository(session)
                        stock_repo = StockRepository(session)
                        widget_data_service = WidgetDataService(
                            stock_repository=stock_repo,
                            analysis_repository=analysis_repo,
                            recommendation_repository=recommendation_repo,
                        )

                        dashboard_service = DashboardRealtimeService(
                            analysis_repository=analysis_repo,
                            recommendation_repository=recommendation_repo,
                            schedule_repository=schedule_repo,
                            widget_repository=widget_repo,
                            stock_repository=stock_repo,
                            widget_data_service=widget_data_service,
                        )

                        update_data = await dashboard_service.get_realtime_dashboard_data(user_id)
                        await websocket.send_json(
                            {
                                "type": "dashboard_update",
                                "data": update_data,
                            }
                        )
            except WebSocketDisconnect:
                break

    except JWTError:
        await websocket.close(code=1008, reason="Invalid token")
    except Exception as e:
        await websocket.close(code=1011, reason=f"Server error: {str(e)}")
    finally:
        manager.disconnect(websocket)
