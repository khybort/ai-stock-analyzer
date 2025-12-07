"""
GraphQL Widget Resolvers
"""
from typing import Optional, List
from strawberry.types import Info
import strawberry

from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.application.use_cases.create_widget_use_case import CreateWidgetUseCase
from src.domain.entities.widget import WidgetType as WidgetTypeEnum
from src.presentation.graphql.types.widget import WidgetType, WidgetTypeEnum
from src.presentation.graphql.inputs.widget import CreateWidgetInput, UpdateWidgetInput
from src.presentation.graphql.middleware.auth import authenticate_graphql_request


@strawberry.type
class WidgetResolver:
    """Widget GraphQL resolver"""
    
    @strawberry.field
    async def get_widget(
        self,
        id: int,
        info: Info = None,
    ) -> Optional[WidgetType]:
        """Get widget by ID"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        repo = WidgetRepository(db)
        widget = await repo.get_by_id(id)
        
        if not widget:
            return None
        
        if widget.user_id != current_user["user_id"]:
            raise ValueError("Not authorized to view this widget")
        
        position = widget.position if hasattr(widget, 'position') else {}
        
        return WidgetType(
            id=widget.id,
            user_id=widget.user_id,
            widget_type=WidgetTypeEnum(widget.widget_type.value),
            title=getattr(widget, 'title', ''),
            config=widget.config,
            position_x=position.get('x', 0) if isinstance(position, dict) else 0,
            position_y=position.get('y', 0) if isinstance(position, dict) else 0,
            width=position.get('width', 200) if isinstance(position, dict) else 200,
            height=position.get('height', 200) if isinstance(position, dict) else 200,
            created_at=widget.created_at,
            updated_at=getattr(widget, 'updated_at', None),
        )
    
    @strawberry.field
    async def list_widgets(
        self,
        widget_type: Optional[str] = None,
        limit: Optional[int] = 10,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[WidgetType]:
        """List widgets"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        repo = WidgetRepository(db)
        
        widget_type_enum = WidgetTypeEnum(widget_type) if widget_type else None
        widgets = await repo.get_by_user_id(current_user["user_id"], widget_type_enum)
        
        result = []
        for w in widgets[offset or 0:(offset or 0) + (limit or 10)]:
            position = w.position if hasattr(w, 'position') else {}
            result.append(
                WidgetType(
                    id=w.id,
                    user_id=w.user_id,
                    widget_type=WidgetTypeEnum(w.widget_type.value),
                    title=getattr(w, 'title', ''),
                    config=w.config,
                    position_x=position.get('x', 0) if isinstance(position, dict) else 0,
                    position_y=position.get('y', 0) if isinstance(position, dict) else 0,
                    width=position.get('width', 200) if isinstance(position, dict) else 200,
                    height=position.get('height', 200) if isinstance(position, dict) else 200,
                    created_at=w.created_at,
                    updated_at=getattr(w, 'updated_at', None),
                )
            )
        return result
    
    @strawberry.mutation
    async def create_widget(
        self,
        input: CreateWidgetInput,
        info: Info = None,
    ) -> WidgetType:
        """Create a new widget"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = WidgetRepository(db)
        
        use_case = CreateWidgetUseCase(repo)
        
        position = {
            "x": input.position_x,
            "y": input.position_y,
            "width": input.width,
            "height": input.height,
        }
        
        widget = await use_case.execute(
            user_id=user_id,
            widget_type=input.widget_type,
            config=input.config,
            position=position,
        )
        
        return WidgetType(
            id=widget.id,
            user_id=widget.user_id,
            widget_type=WidgetTypeEnum(widget.widget_type.value),
            title=input.title,
            config=widget.config,
            position_x=input.position_x,
            position_y=input.position_y,
            width=input.width,
            height=input.height,
            created_at=widget.created_at,
            updated_at=getattr(widget, 'updated_at', None),
        )
    
    @strawberry.mutation
    async def update_widget(
        self,
        id: int,
        input: UpdateWidgetInput,
        info: Info = None,
    ) -> WidgetType:
        """Update widget"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = WidgetRepository(db)
        
        use_case = CreateWidgetUseCase(repo)
        
        position = None
        if any([input.position_x, input.position_y, input.width, input.height]):
            widget = await repo.get_by_id(id)
            if not widget or widget.user_id != user_id:
                raise ValueError("Widget not found or not authorized")
            
            current_position = widget.position if hasattr(widget, 'position') else {}
            position = {
                "x": input.position_x if input.position_x is not None else current_position.get('x', 0),
                "y": input.position_y if input.position_y is not None else current_position.get('y', 0),
                "width": input.width if input.width is not None else current_position.get('width', 200),
                "height": input.height if input.height is not None else current_position.get('height', 200),
            }
        
        widget = await use_case.update_widget(
            widget_id=id,
            user_id=user_id,
            config=input.config,
            position=position,
        )
        
        position_data = widget.position if hasattr(widget, 'position') else {}
        
        return WidgetType(
            id=widget.id,
            user_id=widget.user_id,
            widget_type=WidgetTypeEnum(widget.widget_type.value),
            title=input.title if input.title else getattr(widget, 'title', ''),
            config=widget.config,
            position_x=position_data.get('x', 0) if isinstance(position_data, dict) else 0,
            position_y=position_data.get('y', 0) if isinstance(position_data, dict) else 0,
            width=position_data.get('width', 200) if isinstance(position_data, dict) else 200,
            height=position_data.get('height', 200) if isinstance(position_data, dict) else 200,
            created_at=widget.created_at,
            updated_at=getattr(widget, 'updated_at', None),
        )
    
    @strawberry.mutation
    async def delete_widget(
        self,
        id: int,
        info: Info = None,
    ) -> bool:
        """Delete widget"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        repo = WidgetRepository(db)
        
        use_case = CreateWidgetUseCase(repo)
        await use_case.delete_widget(id, user_id)
        return True

