"""Analysis repository implementation"""
from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc, func
from src.domain.entities.analysis import Analysis, AnalysisType, AnalysisStatus
from src.domain.repositories.analysis_repository import IAnalysisRepository
from src.infrastructure.database.models.analysis import AnalysisModel


class AnalysisRepository(IAnalysisRepository):
    """Analysis repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, analysis: Analysis) -> Analysis:
        """Create a new analysis"""
        analysis_model = AnalysisModel(
            stock_id=analysis.stock_id,
            user_id=analysis.user_id,
            analysis_type=analysis.analysis_type,
            prompt=analysis.prompt,
            result=analysis.result,
            confidence=float(analysis.confidence) if analysis.confidence else None,
            status=analysis.status,
            completed_at=analysis.completed_at,
        )
        self._session.add(analysis_model)
        await self._session.commit()
        await self._session.refresh(analysis_model)
        return self._to_entity(analysis_model)
    
    async def get_by_id(self, analysis_id: int) -> Optional[Analysis]:
        """Get analysis by ID"""
        result = await self._session.execute(
            select(AnalysisModel).where(AnalysisModel.id == analysis_id)
        )
        analysis_model = result.scalar_one_or_none()
        return self._to_entity(analysis_model) if analysis_model else None
    
    async def get_by_stock_id(
        self,
        stock_id: int,
        limit: int = 10,
        offset: int = 0,
    ) -> List[Analysis]:
        """Get analyses for a stock"""
        result = await self._session.execute(
            select(AnalysisModel)
            .where(AnalysisModel.stock_id == stock_id)
            .order_by(desc(AnalysisModel.created_at))
            .limit(limit)
            .offset(offset)
        )
        analysis_models = result.scalars().all()
        return [self._to_entity(model) for model in analysis_models]
    
    async def get_by_user_id(
        self,
        user_id: int,
        limit: int = 10,
        offset: int = 0,
    ) -> List[Analysis]:
        """Get analyses for a user"""
        result = await self._session.execute(
            select(AnalysisModel)
            .where(AnalysisModel.user_id == user_id)
            .order_by(desc(AnalysisModel.created_at))
            .limit(limit)
            .offset(offset)
        )
        analysis_models = result.scalars().all()
        return [self._to_entity(model) for model in analysis_models]
    
    async def get_by_status(
        self,
        status: AnalysisStatus,
        limit: int = 100,
    ) -> List[Analysis]:
        """Get analyses by status"""
        result = await self._session.execute(
            select(AnalysisModel)
            .where(AnalysisModel.status == status)
            .order_by(AnalysisModel.created_at)
            .limit(limit)
        )
        analysis_models = result.scalars().all()
        return [self._to_entity(model) for model in analysis_models]
    
    async def get_by_type(
        self,
        analysis_type: AnalysisType,
        stock_id: Optional[int] = None,
        limit: int = 10,
    ) -> List[Analysis]:
        """Get analyses by type"""
        query = select(AnalysisModel).where(AnalysisModel.analysis_type == analysis_type)
        if stock_id:
            query = query.where(AnalysisModel.stock_id == stock_id)
        
        result = await self._session.execute(
            query.order_by(desc(AnalysisModel.created_at)).limit(limit)
        )
        analysis_models = result.scalars().all()
        return [self._to_entity(model) for model in analysis_models]
    
    async def update(self, analysis: Analysis) -> Analysis:
        """Update analysis"""
        result = await self._session.execute(
            select(AnalysisModel).where(AnalysisModel.id == analysis.id)
        )
        analysis_model = result.scalar_one()
        
        analysis_model.result = analysis.result
        analysis_model.confidence = float(analysis.confidence) if analysis.confidence else None
        analysis_model.status = analysis.status
        analysis_model.completed_at = analysis.completed_at
        
        await self._session.commit()
        await self._session.refresh(analysis_model)
        return self._to_entity(analysis_model)
    
    async def get_latest_by_stock(
        self,
        stock_id: int,
        analysis_type: Optional[AnalysisType] = None,
    ) -> Optional[Analysis]:
        """Get latest analysis for stock"""
        query = (
            select(AnalysisModel)
            .where(AnalysisModel.stock_id == stock_id)
            .order_by(desc(AnalysisModel.created_at))
            .limit(1)
        )
        if analysis_type:
            query = query.where(AnalysisModel.analysis_type == analysis_type)
        
        result = await self._session.execute(query)
        analysis_model = result.scalar_one_or_none()
        return self._to_entity(analysis_model) if analysis_model else None
    
    async def count_by_user(
        self,
        user_id: int,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> int:
        """Count analyses for user in date range"""
        query = select(func.count(AnalysisModel.id)).where(AnalysisModel.user_id == user_id)
        
        if start_date:
            query = query.where(AnalysisModel.created_at >= start_date)
        if end_date:
            query = query.where(AnalysisModel.created_at <= end_date)
        
        result = await self._session.execute(query)
        return result.scalar_one() or 0
    
    @staticmethod
    def _to_entity(analysis_model: Optional[AnalysisModel]) -> Optional[Analysis]:
        """Convert model to entity"""
        if not analysis_model:
            return None
        
        from decimal import Decimal
        
        return Analysis(
            id=analysis_model.id,
            stock_id=analysis_model.stock_id,
            user_id=analysis_model.user_id,
            analysis_type=analysis_model.analysis_type,
            prompt=analysis_model.prompt,
            result=analysis_model.result,
            confidence=Decimal(str(analysis_model.confidence)) if analysis_model.confidence else None,
            status=analysis_model.status,
            created_at=analysis_model.created_at,
            completed_at=analysis_model.completed_at,
        )

