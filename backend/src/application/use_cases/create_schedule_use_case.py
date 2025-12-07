"""Create schedule use case"""
from datetime import datetime, timedelta
from typing import Optional
from src.domain.entities.schedule import Schedule, ScheduleFrequency, ScheduleStatus
from src.domain.repositories.schedule_repository import IScheduleRepository
from src.domain.repositories.stock_repository import IStockRepository


class CreateScheduleUseCase:
    """Use case for creating schedules"""
    
    def __init__(
        self,
        schedule_repository: IScheduleRepository,
        stock_repository: IStockRepository,
    ):
        self._schedule_repository = schedule_repository
        self._stock_repository = stock_repository
    
    async def execute(
        self,
        user_id: int,
        stock_id: int,
        analysis_type: str,
        frequency: str,
        next_run: Optional[datetime] = None,
    ) -> Schedule:
        """Create a new schedule"""
        # Validate stock exists
        stock = await self._stock_repository.get_by_id(stock_id)
        if not stock:
            raise ValueError(f"Stock with id {stock_id} not found")
        
        # Parse frequency
        frequency_enum = ScheduleFrequency(frequency)
        
        # Calculate next_run if not provided
        if next_run is None:
            next_run = self._calculate_next_run(frequency_enum)
        
        # Create schedule
        schedule = Schedule(
            id=None,
            user_id=user_id,
            stock_id=stock_id,
            analysis_type=analysis_type,
            frequency=frequency_enum,
            next_run=next_run,
            status=ScheduleStatus.ACTIVE,
        )
        
        return await self._schedule_repository.create(schedule)
    
    def _calculate_next_run(self, frequency: ScheduleFrequency) -> datetime:
        """Calculate next run time based on frequency"""
        now = datetime.utcnow()
        
        if frequency == ScheduleFrequency.HOURLY:
            return now + timedelta(hours=1)
        elif frequency == ScheduleFrequency.DAILY:
            return now + timedelta(days=1)
        elif frequency == ScheduleFrequency.WEEKLY:
            return now + timedelta(weeks=1)
        elif frequency == ScheduleFrequency.MONTHLY:
            return now + timedelta(days=30)
        else:
            return now + timedelta(hours=1)  # Default to hourly
    
    async def update_schedule(
        self,
        schedule_id: int,
        user_id: int,
        frequency: Optional[str] = None,
        next_run: Optional[datetime] = None,
        status: Optional[str] = None,
    ) -> Schedule:
        """Update schedule"""
        schedule = await self._schedule_repository.get_by_id(schedule_id)
        if not schedule:
            raise ValueError(f"Schedule with id {schedule_id} not found")
        
        # Check ownership
        if schedule.user_id != user_id:
            raise PermissionError("Not authorized to update this schedule")
        
        # Update fields
        if frequency:
            schedule.frequency = ScheduleFrequency(frequency)
        
        if next_run:
            schedule.next_run = next_run
        
        if status:
            status_enum = ScheduleStatus(status)
            if status_enum == ScheduleStatus.ACTIVE:
                schedule.resume()
            elif status_enum == ScheduleStatus.PAUSED:
                schedule.pause()
            elif status_enum == ScheduleStatus.CANCELLED:
                schedule.cancel()
        
        return await self._schedule_repository.update(schedule)
    
    async def delete_schedule(self, schedule_id: int, user_id: int) -> bool:
        """Delete schedule"""
        schedule = await self._schedule_repository.get_by_id(schedule_id)
        if not schedule:
            return False
        
        # Check ownership
        if schedule.user_id != user_id:
            raise PermissionError("Not authorized to delete this schedule")
        
        return await self._schedule_repository.delete(schedule_id)

