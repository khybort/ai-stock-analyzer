"""Recommendation engine service"""
import logging
from decimal import Decimal
from typing import Optional

from src.domain.entities.analysis import Analysis
from src.domain.entities.recommendation import Recommendation
from src.domain.repositories.recommendation_repository import IRecommendationRepository
from src.domain.repositories.stock_repository import IStockRepository
from src.domain.services.recommendation_service import RecommendationService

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
        user_id: Optional[int] = None,
    ) -> Optional[Recommendation]:
        """Generate recommendation from completed analysis with technical indicators and risk profile"""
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

        price_history = [
            float(p.price) for p in historical_prices[-30:]
        ]  # Last 30 prices for better analysis

        # Calculate technical indicators
        technical_indicators = None
        if len(price_history) >= 14:  # Need at least 14 data points for RSI
            try:
                from src.infrastructure.services.technical_analysis import TechnicalAnalysisService

                tech_service = TechnicalAnalysisService()

                # Calculate RSI
                rsi = tech_service.calculate_rsi(price_history, period=14)

                # Calculate MACD
                macd_data = tech_service.calculate_macd(price_history)
                macd_signal = None
                if macd_data and len(macd_data) > 0:
                    last_macd = macd_data[-1]
                    if last_macd.get("macd", 0) > last_macd.get("signal", 0):
                        macd_signal = "bullish"
                    elif last_macd.get("macd", 0) < last_macd.get("signal", 0):
                        macd_signal = "bearish"

                # Calculate Bollinger Bands
                bb_data = tech_service.calculate_bollinger_bands(price_history, period=20)
                bb_position = None
                if bb_data and len(bb_data) > 0:
                    last_bb = bb_data[-1]
                    current_price = float(latest_price.price)
                    if current_price <= last_bb.get("lower_band", 0):
                        bb_position = "lower_band"
                    elif current_price >= last_bb.get("upper_band", 0):
                        bb_position = "upper_band"
                    else:
                        bb_position = "middle"

                technical_indicators = {
                    "rsi": rsi[-1] if rsi else None,
                    "macd_signal": macd_signal,
                    "bollinger_position": bb_position,
                }
            except Exception as e:
                logger.warning(f"Error calculating technical indicators: {e}")

        # Get user risk profile if user_id provided
        risk_profile = None
        if user_id:
            try:
                from src.infrastructure.database.base import AsyncSessionLocal
                from src.infrastructure.database.repositories.risk_profile_repository import (
                    RiskProfileRepository,
                )

                async with AsyncSessionLocal() as session:
                    risk_repo = RiskProfileRepository(session)
                    profile = await risk_repo.get_by_user_id(user_id)
                    if profile:
                        risk_profile = {
                            "risk_tolerance": profile.risk_tolerance.value
                            if profile.risk_tolerance
                            else "moderate",
                            "investment_horizon": profile.investment_horizon.value
                            if profile.investment_horizon
                            else "medium",
                            "income_level": profile.income_level.value
                            if profile.income_level
                            else "medium",
                        }
            except Exception as e:
                logger.debug(f"Error fetching risk profile for user {user_id}: {e}")

        # Generate recommendation type with technical indicators and risk profile
        recommendation_type = self._recommendation_service.generate_recommendation(
            analysis=analysis,
            current_price=latest_price.price,
            historical_data=[Decimal(str(p)) for p in price_history],
            technical_indicators=technical_indicators,
            risk_profile=risk_profile,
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
