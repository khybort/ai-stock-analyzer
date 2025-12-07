"""Widget data aggregation service"""
from typing import Dict, Any, Optional
from datetime import datetime
from src.domain.entities.widget import Widget, WidgetType
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import RecommendationRepository
from src.infrastructure.external.yahoo_finance import YahooFinanceClient
from src.infrastructure.cache.redis_cache import cache
import logging

logger = logging.getLogger(__name__)


class WidgetDataService:
    """Service for aggregating widget data"""
    
    def __init__(
        self,
        stock_repository: StockRepository,
        analysis_repository: AnalysisRepository,
        recommendation_repository: RecommendationRepository,
    ):
        self._stock_repository = stock_repository
        self._analysis_repository = analysis_repository
        self._recommendation_repository = recommendation_repository
        self._yahoo_client = YahooFinanceClient()
    
    async def get_widget_data(self, widget: Widget) -> Dict[str, Any]:
        """Get data for a widget"""
        widget_type = widget.widget_type
        
        if widget_type == WidgetType.STOCK_PRICE:
            return await self._get_stock_price_data(widget)
        elif widget_type == WidgetType.ANALYSIS_SUMMARY:
            return await self._get_analysis_summary_data(widget)
        elif widget_type == WidgetType.RECOMMENDATIONS:
            return await self._get_recommendations_data(widget)
        elif widget_type == WidgetType.PORTFOLIO_SUMMARY:
            return await self._get_portfolio_summary_data(widget)
        elif widget_type == WidgetType.MARKET_TRENDS:
            return await self._get_market_trends_data(widget)
        elif widget_type == WidgetType.CUSTOM_CHART:
            return await self._get_custom_chart_data(widget)
        else:
            return {"error": "Unknown widget type"}
    
    async def _get_stock_price_data(self, widget: Widget) -> Dict[str, Any]:
        """Get stock price data for widget"""
        symbol = widget.get_stock_symbol()
        if not symbol:
            return {"error": "No stock symbol configured"}
        
        # Check cache
        cache_key = f"widget:{widget.id}:stock_price:{symbol}"
        cached = await cache.get(cache_key)
        if cached:
            return cached
        
        # Fetch current price
        price_data = await self._yahoo_client.get_current_price(symbol)
        if not price_data:
            return {"error": "Price data not available"}
        
        # Get historical data for chart
        history = await self._yahoo_client.get_historical_data(symbol, "1d", "5m")
        
        result = {
            "symbol": symbol,
            "current_price": price_data["price"],
            "change": 0,  # Calculate from previous
            "change_percent": 0,
            "volume": price_data["volume"],
            "timestamp": price_data["timestamp"].isoformat(),
            "history": history[-20:] if history else [],  # Last 20 data points
        }
        
        # Cache for 1 minute
        await cache.set(cache_key, result, ttl=60)
        
        return result
    
    async def _get_analysis_summary_data(self, widget: Widget) -> Dict[str, Any]:
        """Get analysis summary data"""
        stock_id = widget.config.get("stock_id")
        if not stock_id:
            return {"error": "No stock_id configured"}
        
        # Get latest analysis
        from src.domain.entities.analysis import AnalysisType
        
        latest = await self._analysis_repository.get_latest_by_stock(
            stock_id,
            AnalysisType.COMPREHENSIVE,
        )
        
        if not latest or not latest.is_completed():
            return {"error": "No completed analysis available"}
        
        return {
            "stock_id": stock_id,
            "analysis_id": latest.id,
            "confidence": float(latest.confidence) if latest.confidence else 0,
            "status": latest.status.value,
            "summary": latest.result.get("summary", "") if latest.result else "",
            "recommendation": latest.result.get("recommendation", "") if latest.result else "",
            "created_at": latest.created_at.isoformat(),
        }
    
    async def _get_recommendations_data(self, widget: Widget) -> Dict[str, Any]:
        """Get recommendations data"""
        user_id = widget.user_id
        limit = widget.config.get("limit", 5)
        
        recommendations = await self._recommendation_repository.get_top_recommendations(
            user_id,
            limit=limit,
        )
        
        return {
            "recommendations": [
                {
                    "id": r.id,
                    "stock_id": r.stock_id,
                    "type": r.recommendation_type.value,
                    "score": float(r.score),
                    "reasoning": r.reasoning,
                    "confidence": float(r.confidence),
                }
                for r in recommendations
            ],
            "total": len(recommendations),
        }
    
    async def _get_portfolio_summary_data(self, widget: Widget) -> Dict[str, Any]:
        """Get portfolio summary data"""
        user_id = widget.user_id
        
        # Get all user's analyses to determine watched stocks
        analyses = await self._analysis_repository.get_by_user_id(user_id, limit=100)
        stock_ids = list(set(a.stock_id for a in analyses))
        
        # Get latest prices for all stocks
        prices = {}
        for stock_id in stock_ids:
            price = await self._stock_repository.get_latest_price(stock_id)
            if price:
                prices[stock_id] = float(price.price)
        
        return {
            "total_stocks": len(stock_ids),
            "total_value": sum(prices.values()),
            "stocks": [
                {"stock_id": sid, "price": prices[sid]}
                for sid in stock_ids
            ],
        }
    
    async def _get_market_trends_data(self, widget: Widget) -> Dict[str, Any]:
        """Get market trends data"""
        user_id = widget.user_id
        
        # Get all recommendations
        recommendations = await self._recommendation_repository.get_by_user_id(user_id, limit=50)
        
        buy_count = len([r for r in recommendations if r.is_buy_recommendation()])
        sell_count = len([r for r in recommendations if r.is_sell_recommendation()])
        hold_count = len([r for r in recommendations if not r.is_buy_recommendation() and not r.is_sell_recommendation()])
        
        return {
            "sentiment": "bullish" if buy_count > sell_count else "bearish" if sell_count > buy_count else "neutral",
            "buy_count": buy_count,
            "sell_count": sell_count,
            "hold_count": hold_count,
            "total": len(recommendations),
        }
    
    async def _get_custom_chart_data(self, widget: Widget) -> Dict[str, Any]:
        """Get custom chart data"""
        chart_type = widget.config.get("chart_type", "line")
        symbol = widget.config.get("symbol")
        
        if not symbol:
            return {"error": "No symbol configured"}
        
        history = await self._yahoo_client.get_historical_data(
            symbol,
            widget.config.get("period", "1mo"),
            widget.config.get("interval", "1d"),
        )
        
        return {
            "chart_type": chart_type,
            "symbol": symbol,
            "data": history if history else [],
        }

