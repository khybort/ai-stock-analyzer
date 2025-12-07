"""Recommendation repository implementation"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, and_
from decimal import Decimal
from src.domain.entities.recommendation import Recommendation, RecommendationType
from src.domain.repositories.recommendation_repository import IRecommendationRepository
from src.infrastructure.database.models.recommendation import RecommendationModel


class RecommendationRepository(IRecommendationRepository):
    """Recommendation repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, recommendation: Recommendation) -> Recommendation:
        """Create a new recommendation"""
        recommendation_model = RecommendationModel(
            stock_id=recommendation.stock_id,
            user_id=recommendation.user_id,
            recommendation_type=recommendation.recommendation_type,
            score=float(recommendation.score),
            reasoning=recommendation.reasoning,
            confidence=float(recommendation.confidence),
        )
        self._session.add(recommendation_model)
        await self._session.commit()
        await self._session.refresh(recommendation_model)
        return self._to_entity(recommendation_model)
    
    async def get_by_id(self, recommendation_id: int) -> Optional[Recommendation]:
        """Get recommendation by ID"""
        result = await self._session.execute(
            select(RecommendationModel).where(RecommendationModel.id == recommendation_id)
        )
        recommendation_model = result.scalar_one_or_none()
        return self._to_entity(recommendation_model) if recommendation_model else None
    
    async def get_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        min_score: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get recommendations for a user"""
        query = select(RecommendationModel).where(RecommendationModel.user_id == user_id)
        if min_score:
            query = query.where(RecommendationModel.score >= float(min_score))
        
        result = await self._session.execute(
            query.order_by(desc(RecommendationModel.score)).limit(limit)
        )
        recommendation_models = result.scalars().all()
        return [self._to_entity(model) for model in recommendation_models]
    
    async def get_by_stock_id(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations for a stock"""
        query = select(RecommendationModel).where(RecommendationModel.stock_id == stock_id)
        if user_id:
            query = query.where(RecommendationModel.user_id == user_id)
        
        result = await self._session.execute(
            query.order_by(desc(RecommendationModel.created_at)).limit(limit)
        )
        recommendation_models = result.scalars().all()
        return [self._to_entity(model) for model in recommendation_models]
    
    async def get_by_type(
        self,
        recommendation_type: RecommendationType,
        user_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Recommendation]:
        """Get recommendations by type"""
        query = select(RecommendationModel).where(
            RecommendationModel.recommendation_type == recommendation_type
        )
        if user_id:
            query = query.where(RecommendationModel.user_id == user_id)
        
        result = await self._session.execute(
            query.order_by(desc(RecommendationModel.score)).limit(limit)
        )
        recommendation_models = result.scalars().all()
        return [self._to_entity(model) for model in recommendation_models]
    
    async def get_top_recommendations(
        self,
        user_id: int,
        limit: int = 10,
        min_confidence: Optional[Decimal] = None,
    ) -> List[Recommendation]:
        """Get top recommendations for user"""
        query = (
            select(RecommendationModel)
            .where(RecommendationModel.user_id == user_id)
            .order_by(desc(RecommendationModel.score))
        )
        if min_confidence:
            query = query.where(RecommendationModel.confidence >= float(min_confidence))
        
        result = await self._session.execute(query.limit(limit))
        recommendation_models = result.scalars().all()
        return [self._to_entity(model) for model in recommendation_models]
    
    async def get_latest_by_stock(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
    ) -> Optional[Recommendation]:
        """Get latest recommendation for stock"""
        query = (
            select(RecommendationModel)
            .where(RecommendationModel.stock_id == stock_id)
            .order_by(desc(RecommendationModel.created_at))
            .limit(1)
        )
        if user_id:
            query = query.where(RecommendationModel.user_id == user_id)
        
        result = await self._session.execute(query)
        recommendation_model = result.scalar_one_or_none()
        return self._to_entity(recommendation_model) if recommendation_model else None
    
    async def update(self, recommendation: Recommendation) -> Recommendation:
        """Update recommendation"""
        result = await self._session.execute(
            select(RecommendationModel).where(RecommendationModel.id == recommendation.id)
        )
        recommendation_model = result.scalar_one()
        
        recommendation_model.recommendation_type = recommendation.recommendation_type
        recommendation_model.score = float(recommendation.score)
        recommendation_model.reasoning = recommendation.reasoning
        recommendation_model.confidence = float(recommendation.confidence)
        
        await self._session.commit()
        await self._session.refresh(recommendation_model)
        return self._to_entity(recommendation_model)
    
    @staticmethod
    def _to_entity(recommendation_model: Optional[RecommendationModel]) -> Optional[Recommendation]:
        """Convert model to entity"""
        if not recommendation_model:
            return None
        
        return Recommendation(
            id=recommendation_model.id,
            stock_id=recommendation_model.stock_id,
            user_id=recommendation_model.user_id,
            recommendation_type=recommendation_model.recommendation_type,
            score=Decimal(str(recommendation_model.score)),
            reasoning=recommendation_model.reasoning,
            confidence=Decimal(str(recommendation_model.confidence)),
            created_at=recommendation_model.created_at,
        )

