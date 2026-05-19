"""Widget repository interface"""
from abc import ABC, abstractmethod
from typing import List, Optional

from src.domain.entities.widget import Widget, WidgetType


class IWidgetRepository(ABC):
    """Widget repository interface"""

    @abstractmethod
    async def create(self, widget: Widget) -> Widget:
        """Create a new widget"""

    @abstractmethod
    async def get_by_id(self, widget_id: int) -> Optional[Widget]:
        """Get widget by ID"""

    @abstractmethod
    async def get_by_user_id(
        self,
        user_id: int,
        widget_type: Optional[WidgetType] = None,
    ) -> List[Widget]:
        """Get widgets for a user"""

    @abstractmethod
    async def update(self, widget: Widget) -> Widget:
        """Update widget"""

    @abstractmethod
    async def delete(self, widget_id: int) -> bool:
        """Delete widget"""

    @abstractmethod
    async def reorder(
        self,
        user_id: int,
        widget_positions: dict[int, int],
    ) -> bool:
        """Reorder widgets"""
