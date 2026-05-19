"""Real-time dashboard data service"""
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List

from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.watchlist_repository import WatchlistRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.infrastructure.services.widget_data_service import WidgetDataService

logger = logging.getLogger(__name__)


class DashboardRealtimeService:
    """Service for real-time dashboard data"""

    def __init__(
        self,
        analysis_repository: AnalysisRepository,
        recommendation_repository: RecommendationRepository,
        schedule_repository: ScheduleRepository,
        widget_repository: WidgetRepository,
        stock_repository: StockRepository,
        widget_data_service: WidgetDataService,
        watchlist_repository: WatchlistRepository = None,
    ):
        self._analysis_repository = analysis_repository
        self._recommendation_repository = recommendation_repository
        self._schedule_repository = schedule_repository
        self._widget_repository = widget_repository
        self._stock_repository = stock_repository
        self._widget_data_service = widget_data_service
        self._watchlist_repository = watchlist_repository

    async def get_realtime_dashboard_data(self, user_id: int) -> Dict[str, Any]:
        """Get real-time dashboard data for user - Enhanced with more data sources"""
        cache_key = f"dashboard:realtime:{user_id}"
        cached = await cache.get(cache_key)

        if cached:
            # Check if cache is fresh (less than 15 seconds old for more frequent updates)
            cache_time = cached.get("_cached_at")
            if cache_time:
                cache_dt = datetime.fromisoformat(cache_time)
                if (datetime.utcnow() - cache_dt).total_seconds() < 15:
                    return cached

        # Get latest analyses with more details
        analyses = await self._analysis_repository.get_by_user_id(user_id, limit=20, offset=0)
        latest_analyses = []
        for a in analyses[:10]:  # Latest 10 for better overview
            stock = await self._stock_repository.get_by_id(a.stock_id)
            latest_analyses.append(
                {
                    "id": a.id,
                    "stock_id": a.stock_id,
                    "stock_symbol": stock.symbol if stock else None,
                    "stock_name": stock.name if stock else None,
                    "type": a.analysis_type.value,
                    "status": a.status.value,
                    "confidence": float(a.confidence) if a.confidence else None,
                    "created_at": a.created_at.isoformat(),
                    "completed_at": a.completed_at.isoformat() if a.completed_at else None,
                }
            )

        # Get latest recommendations with stock details
        recommendations = await self._recommendation_repository.get_top_recommendations(
            user_id,
            limit=10,  # More recommendations for better insights
        )
        latest_recommendations = []
        for r in recommendations:
            stock = await self._stock_repository.get_by_id(r.stock_id)
            price = await self._stock_repository.get_latest_price(r.stock_id)
            latest_recommendations.append(
                {
                    "id": r.id,
                    "stock_id": r.stock_id,
                    "stock_symbol": stock.symbol if stock else None,
                    "stock_name": stock.name if stock else None,
                    "current_price": float(price.price) if price else None,
                    "type": r.recommendation_type.value,
                    "score": float(r.score),
                    "reasoning": r.reasoning,
                    "confidence": float(r.confidence),
                    "created_at": r.created_at.isoformat() if hasattr(r, "created_at") else None,
                }
            )

        # Get active schedules
        from src.domain.entities.schedule import ScheduleStatus

        schedules = await self._schedule_repository.get_by_user_id(user_id, ScheduleStatus.ACTIVE)
        active_schedules = [
            {
                "id": s.id,
                "stock_id": s.stock_id,
                "frequency": s.frequency.value,
                "next_run": s.next_run.isoformat(),
            }
            for s in schedules
        ]

        # Get widgets with real-time data
        widgets = await self._widget_repository.get_by_user_id(user_id)
        widget_data = {}
        for widget in widgets[:10]:  # Limit to 10 widgets
            try:
                data = await self._widget_data_service.get_widget_data(widget)
                widget_data[widget.id] = {
                    "type": widget.widget_type.value,
                    "data": data,
                    "updated_at": widget.updated_at.isoformat(),
                }
            except Exception as e:
                logger.error(f"Error getting widget data for {widget.id}: {e}")

        # Get watched stocks from watchlist and analyses
        watched_stocks = []

        # First, get stocks from watchlist
        if self._watchlist_repository:
            watchlist_entries = await self._watchlist_repository.get_by_user_id(user_id, limit=10)
            watchlist_stock_ids = [entry.stock_id for entry in watchlist_entries]
        else:
            watchlist_stock_ids = []

        # Also include stocks from recent analyses
        analysis_stock_ids = list(set(a.stock_id for a in analyses))

        # Combine and deduplicate
        all_stock_ids = list(set(watchlist_stock_ids + analysis_stock_ids))[:10]

        # Get real-time prices for watched stocks
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo_client = get_stock_data_client()

        for stock_id in all_stock_ids:
            stock = await self._stock_repository.get_by_id(stock_id)
            if not stock:
                continue

            # Try to get fresh price from Yahoo Finance for real-time data
            fresh_price_data = await yahoo_client.get_current_price(stock.symbol)
            if fresh_price_data:
                # Update database with fresh price
                price_entity = yahoo_client.to_stock_price_entity(stock.id, fresh_price_data)
                await self._stock_repository.add_price(price_entity)

                watched_stocks.append(
                    {
                        "id": stock.id,
                        "symbol": stock.symbol,
                        "name": stock.name,
                        "price": float(fresh_price_data["price"]),
                        "change": float(fresh_price_data.get("change", 0)),
                        "change_percent": float(fresh_price_data.get("change_percent", 0)),
                        "volume": fresh_price_data.get("volume", 0),
                        "timestamp": fresh_price_data["timestamp"].isoformat(),
                    }
                )
            else:
                # Fallback to database price
                price = await self._stock_repository.get_latest_price(stock_id)
                if price:
                    watched_stocks.append(
                        {
                            "id": stock.id,
                            "symbol": stock.symbol,
                            "name": stock.name,
                            "price": float(price.price),
                            "timestamp": price.timestamp.isoformat(),
                        }
                    )

        # Get market summary for context
        market_summary = None
        try:
            from src.infrastructure.external.market_screener import market_screener

            trending = await market_screener.get_trending(count=5)
            gainers = await market_screener.get_day_gainers(count=5)
            market_summary = {
                "trending": trending[:5],
                "gainers": gainers[:5],
            }
        except Exception as e:
            logger.debug(f"Could not fetch market summary: {e}")

        # Portfolio summary would require wallet repository injection
        # Skip for now to avoid session issues

        result = {
            "latest_analyses": latest_analyses,
            "latest_recommendations": latest_recommendations,
            "active_schedules": active_schedules,
            "widgets": widget_data,
            "watched_stocks": watched_stocks,
            "market_summary": market_summary,
            "_cached_at": datetime.utcnow().isoformat(),
        }

        # Cache for 15 seconds (more frequent updates)
        await cache.set(cache_key, result, ttl=15)

        return result
