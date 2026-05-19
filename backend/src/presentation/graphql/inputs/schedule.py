"""
GraphQL Schedule Input Types
"""
from typing import Optional

import strawberry


@strawberry.input
class CreateScheduleInput:
    """Create schedule input"""

    stock_id: int
    analysis_type: str
    frequency: str


@strawberry.input
class UpdateScheduleInput:
    """Update schedule input"""

    frequency: Optional[str] = None
    status: Optional[str] = None
