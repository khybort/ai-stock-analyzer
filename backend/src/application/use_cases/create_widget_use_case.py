"""Create widget use case"""
from typing import Dict, Any, Optional
from src.domain.entities.widget import Widget, WidgetType
from src.domain.repositories.widget_repository import IWidgetRepository


class CreateWidgetUseCase:
    """Use case for creating widgets"""
    
    def __init__(self, widget_repository: IWidgetRepository):
        self._widget_repository = widget_repository
    
    async def execute(
        self,
        user_id: int,
        widget_type: str,
        config: Dict[str, Any],
        position: int = 0,
    ) -> Widget:
        """Create a new widget"""
        widget_type_enum = WidgetType(widget_type)
        
        # Validate config based on widget type
        self._validate_config(widget_type_enum, config)
        
        widget = Widget(
            id=None,
            user_id=user_id,
            widget_type=widget_type_enum,
            config=config,
            position=position,
        )
        
        return await self._widget_repository.create(widget)
    
    async def update_widget(
        self,
        widget_id: int,
        user_id: int,
        config: Optional[Dict[str, Any]] = None,
        position: Optional[int] = None,
    ) -> Widget:
        """Update widget"""
        widget = await self._widget_repository.get_by_id(widget_id)
        if not widget:
            raise ValueError(f"Widget with id {widget_id} not found")
        
        # Check ownership
        if widget.user_id != user_id:
            raise PermissionError("Not authorized to update this widget")
        
        # Update fields
        if config is not None:
            self._validate_config(widget.widget_type, config)
            widget.update_config(config)
        
        if position is not None:
            widget.update_position(position)
        
        return await self._widget_repository.update(widget)
    
    async def delete_widget(self, widget_id: int, user_id: int) -> bool:
        """Delete widget"""
        widget = await self._widget_repository.get_by_id(widget_id)
        if not widget:
            return False
        
        # Check ownership
        if widget.user_id != user_id:
            raise PermissionError("Not authorized to delete this widget")
        
        return await self._widget_repository.delete(widget_id)
    
    def _validate_config(self, widget_type: WidgetType, config: Dict[str, Any]) -> None:
        """Validate widget configuration"""
        if widget_type == WidgetType.STOCK_PRICE:
            if "stock_symbol" not in config:
                raise ValueError("stock_symbol is required for stock_price widget")
        
        elif widget_type == WidgetType.ANALYSIS_SUMMARY:
            if "stock_id" not in config:
                raise ValueError("stock_id is required for analysis_summary widget")
        
        elif widget_type == WidgetType.RECOMMENDATIONS:
            # No specific requirements
            pass
        
        elif widget_type == WidgetType.CUSTOM_CHART:
            if "chart_type" not in config:
                raise ValueError("chart_type is required for custom_chart widget")

