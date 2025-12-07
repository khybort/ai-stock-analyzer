"""Recommendation repository interface"""
from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime
from src.domain.entities.recommendation import Recommendation, RecommendationType
from decimal import Decimal


class IRecommendationRepository(ABC):
    """Recommendation repository interface"""
    
    @abstractmethod
    async def create(self, recommendation: Recommendation) -> Recommendation:
        """Create a new recommendation"""
        pass
    
    @abstractmethod
    async def get_by_id(self, recommendation_id: int) -> Optional[Recommendation]:
        """Get recommendation by ID"""
        pass
    
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        min_score: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get recommendations for a user"""
        pass
    
    @abstractmethod
    async def get_by_stock_id(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations for a stock"""
        pass
    
    @abstractmethod
    async def get_by_type(
        self,
        recommendation_type: RecommendationType,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations by type"""
        pass
    
    @abstractmethod
    async def get_top_recommendations(
        self,
        user_id: int,
        limit: int = 10,
        min_confidence: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get top recommendations for user"""
        pass
    
    @abstractmethod
    async def get_latest_by_stock(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[Recommendation]:
        """Get latest recommendation for stock"""
        pass
    
    @abstractmethod
    async def update(self, recommendation: Recommendation) -> Recommendation:
        """Update recommendation"""
        pass

