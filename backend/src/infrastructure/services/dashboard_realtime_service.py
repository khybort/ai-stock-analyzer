"""Real-time dashboard data service"""
from typing import Dict, Any, List
from datetime import datetime, timedelta
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import RecommendationRepository
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.services.widget_data_service import WidgetDataService
from src.infrastructure.cache.redis_cache import cache
import logging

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
    ):
        self._analysis_repository = analysis_repository
        self._recommendation_repository = recommendation_repository
        self._schedule_repository = schedule_repository
        self._widget_repository = widget_repository
        self._stock_repository = stock_repository
        self._widget_data_service = widget_data_service
    
    async def get_realtime_dashboard_data(self, user_id: int) -> Dict[str, Any]:
        """Get real-time dashboard data for user"""
        cache_key = f"dashboard:realtime:{user_id}"
        cached = await cache.get(cache_key)
        
        if cached:
            # Check if cache is fresh (less than 30 seconds old)
            cache_time = cached.get("_cached_at")
            if cache_time:
                cache_dt = datetime.fromisoformat(cache_time)
                if (datetime.utcnow() - cache_dt).total_seconds() < 30:
                    return cached
        
        # Get latest analyses
        analyses = await self._analysis_repository.get_by_user_id(user_id, limit=10, offset=0)
        latest_analyses = [
            {
                "id": a.id,
                "stock_id": a.stock_id,
                "type": a.analysis_type.value,
                "status": a.status.value,
                "confidence": float(a.confidence) if a.confidence else None,
                "created_at": a.created_at.isoformat(),
            }
            for a in analyses[:5]  # Latest 5
        ]
        
        # Get latest recommendations
        recommendations = await self._recommendation_repository.get_top_recommendations(
            user_id,
            limit=5,
        )
        latest_recommendations = [
            {
                "id": r.id,
                "stock_id": r.stock_id,
                "type": r.recommendation_type.value,
                "score": float(r.score),
                "reasoning": r.reasoning,
                "confidence": float(r.confidence),
            }
            for r in recommendations
        ]
        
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
        
        # Get watched stocks with latest prices
        stock_ids = list(set(a.stock_id for a in analyses))
        watched_stocks = []
        for stock_id in stock_ids[:10]:  # Limit to 10 stocks
            stock = await self._stock_repository.get_by_id(stock_id)
            price = await self._stock_repository.get_latest_price(stock_id)
            if stock and price:
                watched_stocks.append({
                    "id": stock.id,
                    "symbol": stock.symbol,
                    "name": stock.name,
                    "price": float(price.price),
                    "timestamp": price.timestamp.isoformat(),
                })
        
        result = {
            "latest_analyses": latest_analyses,
            "latest_recommendations": latest_recommendations,
            "active_schedules": active_schedules,
            "widgets": widget_data,
            "watched_stocks": watched_stocks,
            "_cached_at": datetime.utcnow().isoformat(),
        }
        
        # Cache for 30 seconds
        await cache.set(cache_key, result, ttl=30)
        
        return result

