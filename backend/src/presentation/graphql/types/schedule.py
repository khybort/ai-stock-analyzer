"""
GraphQL Schedule Types
"""
from datetime import datetime
from enum import Enum
from typing import Optional

import strawberry


class ScheduleFrequencyEnum(str, Enum):
    """Schedule frequency enum"""

    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class ScheduleStatusEnum(str, Enum):
    """Schedule status enum"""

    ACTIVE = "active"
    INACTIVE = "inactive"
    PAUSED = "paused"


# Convert to Strawberry enums
ScheduleFrequencyEnum = strawberry.enum(ScheduleFrequencyEnum)
ScheduleStatusEnum = strawberry.enum(ScheduleStatusEnum)


@strawberry.type
class ScheduleType:
    """Schedule GraphQL type"""

    id: int
    user_id: int
    stock_id: int
    analysis_type: str
    frequency: ScheduleFrequencyEnum
    status: ScheduleStatusEnum
    next_run_at: Optional[datetime] = None
    last_run_at: Optional[datetime] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
