"""Widget repository implementation"""
from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from src.domain.entities.widget import Widget, WidgetType
from src.domain.repositories.widget_repository import IWidgetRepository
from src.infrastructure.database.models.widget import WidgetModel


class WidgetRepository(IWidgetRepository):
    """Widget repository implementation"""
    
    def __init__(self, session: AsyncSession):
        self._session = session
    
    async def create(self, widget: Widget) -> Widget:
        """Create a new widget"""
        widget_model = WidgetModel(
            user_id=widget.user_id,
            widget_type=widget.widget_type,
            config=widget.config,
            position=widget.position,
        )
        self._session.add(widget_model)
        await self._session.commit()
        await self._session.refresh(widget_model)
        return self._to_entity(widget_model)
    
    async def get_by_id(self, widget_id: int) -> Optional[Widget]:
        """Get widget by ID"""
        result = await self._session.execute(
            select(WidgetModel).where(WidgetModel.id == widget_id)
        )
        widget_model = result.scalar_one_or_none()
        return self._to_entity(widget_model) if widget_model else None
    
    async def get_by_user_id(
        self,
        user_id: int,
        widget_type: Optional[WidgetType] = None,
    ) -> List[Widget]:
        """Get widgets for a user"""
        query = select(WidgetModel).where(WidgetModel.user_id == user_id)
        if widget_type:
            query = query.where(WidgetModel.widget_type == widget_type)
        
        result = await self._session.execute(query.order_by(WidgetModel.position))
        widget_models = result.scalars().all()
        return [self._to_entity(model) for model in widget_models]
    
    async def update(self, widget: Widget) -> Widget:
        """Update widget"""
        result = await self._session.execute(
            select(WidgetModel).where(WidgetModel.id == widget.id)
        )
        widget_model = result.scalar_one()
        
        widget_model.config = widget.config
        widget_model.position = widget.position
        
        await self._session.commit()
        await self._session.refresh(widget_model)
        return self._to_entity(widget_model)
    
    async def delete(self, widget_id: int) -> bool:
        """Delete widget"""
        result = await self._session.execute(
            select(WidgetModel).where(WidgetModel.id == widget_id)
        )
        widget_model = result.scalar_one_or_none()
        if not widget_model:
            return False
        
        await self._session.delete(widget_model)
        await self._session.commit()
        return True
    
    async def reorder(
        self,
        user_id: int,
        widget_positions: dict[int, int],
    ) -> bool:
        """Reorder widgets"""
        widgets = await self.get_by_user_id(user_id)
        
        for widget in widgets:
            if widget.id in widget_positions:
                widget.update_position(widget_positions[widget.id])
                await self.update(widget)
        
        return True
    
    @staticmethod
    def _to_entity(widget_model: Optional[WidgetModel]) -> Optional[Widget]:
        """Convert model to entity"""
        if not widget_model:
            return None
        
        return Widget(
            id=widget_model.id,
            user_id=widget_model.user_id,
            widget_type=widget_model.widget_type,
            config=widget_model.config,
            position=widget_model.position,
            created_at=widget_model.created_at,
            updated_at=widget_model.updated_at,
        )

