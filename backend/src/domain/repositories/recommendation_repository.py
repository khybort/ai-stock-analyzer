"""Recommendation repository interface"""
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import List, Optional

from src.domain.entities.recommendation import Recommendation, RecommendationType


class IRecommendationRepository(ABC):
    """Recommendation repository interface"""

    @abstractmethod
    async def create(self, recommendation: Recommendation) -> Recommendation:
        """Create a new recommendation"""

    @abstractmethod
    async def get_by_id(self, recommendation_id: int) -> Optional[Recommendation]:
        """Get recommendation by ID"""

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        min_score: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get recommendations for a user"""

    @abstractmethod
    async def get_by_stock_id(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations for a stock"""

    @abstractmethod
    async def get_by_type(
        self,
        recommendation_type: RecommendationType,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations by type"""

    @abstractmethod
    async def get_top_recommendations(
        self,
        user_id: int,
        limit: int = 10,
        min_confidence: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get top recommendations for user"""

    @abstractmethod
    async def get_latest_by_stock(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[Recommendation]:
        """Get latest recommendation for stock"""

    @abstractmethod
    async def update(self, recommendation: Recommendation) -> Recommendation:
        """Update recommendation"""
