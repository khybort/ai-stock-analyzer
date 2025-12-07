"""Get recommendations use case"""
from typing import List, Optional
from decimal import Decimal
from src.domain.entities.recommendation import Recommendation
from src.domain.repositories.recommendation_repository import IRecommendationRepository
from src.domain.repositories.stock_repository import IStockRepository


class GetRecommendationsUseCase:
    """Use case for getting recommendations"""
    
    def __init__(
        self,
        recommendation_repository: IRecommendationRepository,
        stock_repository: IStockRepository,
    ):
        self._recommendation_repository = recommendation_repository
        self._stock_repository = stock_repository
    
    async def get_user_recommendations(
        self,
        user_id: int,
        limit: int = 10,
        min_score: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get recommendations for user"""
        return await self._recommendation_repository.get_by_user_id(
            user_id,
            limit,
            min_score,
        )
    
    async def get_top_recommendations(
        self,
        user_id: int,
        limit: int = 10,
        min_confidence: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get top recommendations for user"""
        return await self._recommendation_repository.get_top_recommendations(
            user_id,
            limit,
            min_confidence,
        )
    
    async def get_stock_recommendations(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations for a stock"""
        # Validate stock exists
        stock = await self._stock_repository.get_by_id(stock_id)
        if not stock:
            raise ValueError(f"Stock with id {stock_id} not found")
        
        return await self._recommendation_repository.get_by_stock_id(
            stock_id,
            user_id,
            limit,
        )
    
    async def get_latest_recommendation(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[Recommendation]:
        """Get latest recommendation for stock"""
        return await self._recommendation_repository.get_latest_by_stock(
            stock_id,
            user_id,
        )

