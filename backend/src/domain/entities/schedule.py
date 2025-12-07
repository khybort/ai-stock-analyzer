"""Schedule entity"""
from datetime import datetime, timedelta
from typing import Optional
from enum import Enum


class ScheduleFrequency(str, Enum):
    """Schedule frequency"""
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"
    CUSTOM = "custom"


class ScheduleStatus(str, Enum):
    """Schedule status"""
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Schedule:
    """Schedule domain entity"""
    
    def __init__(
        self,
        id: Optional[int],
        user_id: int,
        stock_id: int,
        analysis_type: str,
        frequency: ScheduleFrequency,
        next_run: datetime,
        last_run: Optional[datetime] = None,
        status: ScheduleStatus = ScheduleStatus.ACTIVE,
        created_at: Optional[datetime] = None,
    ):
        self.id = id
        self.user_id = user_id
        self.stock_id = stock_id
        self.analysis_type = analysis_type
        self.frequency = frequency
        self.next_run = next_run
        self.last_run = last_run
        self.status = status
        self.created_at = created_at or datetime.utcnow()
    
    def calculate_next_run(self) -> datetime:
        """Calculate next run time based on frequency"""
        if self.frequency == ScheduleFrequency.HOURLY:
            return datetime.utcnow() + timedelta(hours=1)
        elif self.frequency == ScheduleFrequency.DAILY:
            return datetime.utcnow() + timedelta(days=1)
        elif self.frequency == ScheduleFrequency.WEEKLY:
            return datetime.utcnow() + timedelta(weeks=1)
        elif self.frequency == ScheduleFrequency.MONTHLY:
            return datetime.utcnow() + timedelta(days=30)
        else:
            return self.next_run
    
    def execute(self) -> None:
        """Mark schedule as executed"""
        self.last_run = datetime.utcnow()
        self.next_run = self.calculate_next_run()
    
    def pause(self) -> None:
        """Pause schedule"""
        self.status = ScheduleStatus.PAUSED
    
    def resume(self) -> None:
        """Resume schedule"""
        self.status = ScheduleStatus.ACTIVE
        if self.next_run < datetime.utcnow():
            self.next_run = self.calculate_next_run()
    
    def cancel(self) -> None:
        """Cancel schedule"""
        self.status = ScheduleStatus.CANCELLED
    
    def is_due(self) -> bool:
        """Check if schedule is due for execution"""
        return (
            self.status == ScheduleStatus.ACTIVE
            and self.next_run <= datetime.utcnow()
        )

