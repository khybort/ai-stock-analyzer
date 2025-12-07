"""Recommendation engine service"""
from typing import Optional
from decimal import Decimal
from src.domain.entities.analysis import Analysis
from src.domain.entities.recommendation import Recommendation
from src.domain.repositories.recommendation_repository import IRecommendationRepository
from src.domain.repositories.stock_repository import IStockRepository
from src.domain.services.recommendation_service import RecommendationService
import logging

logger = logging.getLogger(__name__)


class RecommendationEngine:
    """Recommendation engine for generating stock recommendations"""
    
    def __init__(
        self,
        recommendation_repository: IRecommendationRepository,
        stock_repository: IStockRepository,
        recommendation_service: RecommendationService,
    ):
        self._recommendation_repository = recommendation_repository
        self._stock_repository = stock_repository
        self._recommendation_service = recommendation_service
    
    async def generate_from_analysis(
        self,
        analysis: Analysis,
    ) -> Optional[Recommendation]:
        """Generate recommendation from completed analysis"""
        if not analysis.is_completed() or not analysis.result:
            return None
        
        # Get stock price data
        latest_price = await self._stock_repository.get_latest_price(analysis.stock_id)
        if not latest_price:
            logger.warning(f"No price data for stock {analysis.stock_id}")
            return None
        
        # Get historical prices for trend analysis
        from datetime import datetime, timedelta
        from src.domain.value_objects.time_range import TimeRange
        
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=30)
        time_range = TimeRange(start_time, end_time)
        
        historical_prices = await self._stock_repository.get_prices_in_range(
            analysis.stock_id,
            time_range,
        )
        
        price_history = [p.price for p in historical_prices[-10:]]  # Last 10 prices
        
        # Generate recommendation type
        recommendation_type = self._recommendation_service.generate_recommendation(
            analysis=analysis,
            current_price=latest_price.price,
            historical_data=price_history,
        )
        
        # Calculate score
        score = self._recommendation_service.calculate_recommendation_score(
            recommendation_type=recommendation_type,
            confidence=analysis.confidence or Decimal("0.5"),
        )
        
        # Generate reasoning
        reasoning = self._recommendation_service.generate_reasoning(
            analysis=analysis,
            recommendation_type=recommendation_type,
        )
        
        # Create recommendation
        recommendation = Recommendation(
            id=None,
            stock_id=analysis.stock_id,
            user_id=analysis.user_id,
            recommendation_type=recommendation_type,
            score=score,
            reasoning=reasoning,
            confidence=analysis.confidence or Decimal("0.5"),
        )
        
        # Save to repository
        return await self._recommendation_repository.create(recommendation)
    
    async def update_recommendation_for_stock(
        self,
        stock_id: int,
        user_id: int,
    ) -> Optional[Recommendation]:
        """Update recommendation for stock based on latest analysis"""
        # Get latest analysis from analysis repository
        from src.domain.entities.analysis import AnalysisType
        from src.domain.repositories.analysis_repository import IAnalysisRepository
        
        # This method would need analysis repository injected
        # For now, return None - recommendation is generated automatically
        # when analysis completes via Kafka event handler
        return None

