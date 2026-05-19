"""Schedule repository implementation"""
from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from src.domain.entities.schedule import Schedule, ScheduleStatus
from src.domain.repositories.schedule_repository import IScheduleRepository
from src.infrastructure.database.models.schedule import ScheduleModel


class ScheduleRepository(IScheduleRepository):
    """Schedule repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, schedule: Schedule) -> Schedule:
        """Create a new schedule"""
        schedule_model = ScheduleModel(
            user_id=schedule.user_id,
            stock_id=schedule.stock_id,
            analysis_type=schedule.analysis_type,
            frequency=schedule.frequency,
            next_run=schedule.next_run,
            last_run=schedule.last_run,
            status=schedule.status,
        )
        self._session.add(schedule_model)
        await self._session.commit()
        await self._session.refresh(schedule_model)
        return self._to_entity(schedule_model)
    
    async def get_by_id(self, schedule_id: int) -> Optional[Schedule]:
        """Get schedule by ID"""
        result = await self._session.execute(
            select(ScheduleModel).where(ScheduleModel.id == schedule_id)
        )
        schedule_model = result.scalar_one_or_none()
        return self._to_entity(schedule_model) if schedule_model else None
    
    async def get_by_user_id(
        self,
        user_id: int,
        status: Optional[ScheduleStatus] = None,
    ) -> List[Schedule]:
        """Get schedules for a user"""
        query = select(ScheduleModel).where(ScheduleModel.user_id == user_id)
        if status:
            query = query.where(ScheduleModel.status == status)
        
        result = await self._session.execute(query.order_by(ScheduleModel.next_run))
        schedule_models = result.scalars().all()
        return [self._to_entity(model) for model in schedule_models]
    
    async def get_due_schedules(
        self,
        before: datetime,
        status: ScheduleStatus = ScheduleStatus.ACTIVE,
    ) -> List[Schedule]:
        """Get schedules due for execution"""
        result = await self._session.execute(
            select(ScheduleModel)
            .where(
                and_(
                    ScheduleModel.status == status,
                    ScheduleModel.next_run <= before,
                )
            )
            .order_by(ScheduleModel.next_run)
        )
        schedule_models = result.scalars().all()
        return [self._to_entity(model) for model in schedule_models]
    
    async def get_all_active(self) -> List[Schedule]:
        """Get every schedule whose status is ACTIVE."""
        result = await self._session.execute(
            select(ScheduleModel)
            .where(ScheduleModel.status == ScheduleStatus.ACTIVE)
            .order_by(ScheduleModel.next_run)
        )
        schedule_models = result.scalars().all()
        return [self._to_entity(model) for model in schedule_models]

    async def update(self, schedule: Schedule) -> Schedule:
        """Update schedule"""
        result = await self._session.execute(
            select(ScheduleModel).where(ScheduleModel.id == schedule.id)
        )
        schedule_model = result.scalar_one()
        
        schedule_model.frequency = schedule.frequency
        schedule_model.next_run = schedule.next_run
        schedule_model.last_run = schedule.last_run
        schedule_model.status = schedule.status
        
        await self._session.commit()
        await self._session.refresh(schedule_model)
        return self._to_entity(schedule_model)
    
    async def delete(self, schedule_id: int) -> bool:
        """Delete schedule"""
        result = await self._session.execute(
            select(ScheduleModel).where(ScheduleModel.id == schedule_id)
        )
        schedule_model = result.scalar_one_or_none()
        if not schedule_model:
            return False
        
        await self._session.delete(schedule_model)
        await self._session.commit()
        return True
    
    async def get_by_stock_id(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
    ) -> List[Schedule]:
        """Get schedules for a stock"""
        query = select(ScheduleModel).where(ScheduleModel.stock_id == stock_id)
        if user_id:
            query = query.where(ScheduleModel.user_id == user_id)
        
        result = await self._session.execute(query.order_by(ScheduleModel.next_run))
        schedule_models = result.scalars().all()
        return [self._to_entity(model) for model in schedule_models]
    
    @staticmethod
    def _to_entity(schedule_model: Optional[ScheduleModel]) -> Optional[Schedule]:
        """Convert model to entity"""
        if not schedule_model:
            return None
        
        return Schedule(
            id=schedule_model.id,
            user_id=schedule_model.user_id,
            stock_id=schedule_model.stock_id,
            analysis_type=schedule_model.analysis_type,
            frequency=schedule_model.frequency,
            next_run=schedule_model.next_run,
            last_run=schedule_model.last_run,
            status=schedule_model.status,
            created_at=schedule_model.created_at,
        )

