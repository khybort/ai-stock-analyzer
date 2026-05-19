"""
GraphQL Widget Input Types
"""
from typing import Any, Optional

import strawberry
from strawberry.scalars import JSON


@strawberry.input
class CreateWidgetInput:
    """Create widget input"""

    widget_type: str
    title: str
    config: JSON
    position_x: int
    position_y: int
    width: int
    height: int


@strawberry.input
class UpdateWidgetInput:
    """Update widget input"""

    title: Optional[str] = None
    config: Optional[JSON] = None
    position_x: Optional[int] = None
    position_y: Optional[int] = None
    width: Optional[int] = None
    height: Optional[int] = None
