"""Schedule repository interface"""
from abc import ABC, abstractmethod
from typing import Optional, List
from datetime import datetime
from src.domain.entities.schedule import Schedule, ScheduleStatus


class IScheduleRepository(ABC):
    """Schedule repository interface"""
    
    @abstractmethod
    async def create(self, schedule: Schedule) -> Schedule:
        """Create a new schedule"""
        pass
    
    @abstractmethod
    async def get_by_id(self, schedule_id: int) -> Optional[Schedule]:
        """Get schedule by ID"""
        pass
    
    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: int,
        status: Optional[ScheduleStatus] = None,
    ) -> List[Schedule]:
        """Get schedules for a user"""
        pass
    
    @abstractmethod
    async def get_due_schedules(
        self,
        before: datetime,
        status: ScheduleStatus = ScheduleStatus.ACTIVE,
    ) -> List[Schedule]:
        """Get schedules due for execution"""
        pass
    
    @abstractmethod
    async def update(self, schedule: Schedule) -> Schedule:
        """Update schedule"""
        pass
    
    @abstractmethod
    async def delete(self, schedule_id: int) -> bool:
        """Delete schedule"""
        pass
    
    @abstractmethod
    async def get_by_stock_id(
        self,
        stock_id: int,
        user_id: Optional[int] = None,
    ) -> List[Schedule]:
        """Get schedules for a stock"""
        pass

