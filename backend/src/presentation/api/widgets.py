"""Widget endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.application.use_cases.create_widget_use_case import CreateWidgetUseCase
from src.application.dtos.widget import (
    CreateWidgetRequest,
    UpdateWidgetRequest,
    WidgetResponse,
    WidgetListResponse,
    WidgetDataResponse,
)
from src.presentation.middleware.auth import get_current_user

router = APIRouter()


@router.post("", response_model=WidgetResponse, status_code=status.HTTP_201_CREATED)
async def create_widget(
    request: CreateWidgetRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new widget"""
    user_id = current_user["user_id"]
    repo = WidgetRepository(db)
    
    use_case = CreateWidgetUseCase(repo)
    
    widget = await use_case.execute(
        user_id=user_id,
        widget_type=request.widget_type,
        config=request.config,
        position=request.position,
    )
    
    return WidgetResponse(
        id=widget.id,
        user_id=widget.user_id,
        widget_type=widget.widget_type.value,
        config=widget.config,
        position=widget.position,
        created_at=widget.created_at,
        updated_at=widget.updated_at,
    )


@router.get("", response_model=WidgetListResponse)
async def list_widgets(
    widget_type: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List widgets for current user"""
    user_id = current_user["user_id"]
    repo = WidgetRepository(db)
    
    from src.domain.entities.widget import WidgetType
    
    widget_type_enum = WidgetType(widget_type) if widget_type else None
    
    widgets = await repo.get_by_user_id(user_id, widget_type_enum)
    
    return WidgetListResponse(
        widgets=[
            WidgetResponse(
                id=w.id,
                user_id=w.user_id,
                widget_type=w.widget_type.value,
                config=w.config,
                position=w.position,
                created_at=w.created_at,
                updated_at=w.updated_at,
            )
            for w in widgets
        ],
        total=len(widgets),
    )


@router.get("/{widget_id}", response_model=WidgetResponse)
async def get_widget(
    widget_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get widget by ID"""
    repo = WidgetRepository(db)
    widget = await repo.get_by_id(widget_id)
    
    if not widget:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Widget not found",
        )
    
    if widget.user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this widget",
        )
    
    return WidgetResponse(
        id=widget.id,
        user_id=widget.user_id,
        widget_type=widget.widget_type.value,
        config=widget.config,
        position=widget.position,
        created_at=widget.created_at,
        updated_at=widget.updated_at,
    )


@router.put("/{widget_id}", response_model=WidgetResponse)
async def update_widget(
    widget_id: int,
    request: UpdateWidgetRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update widget"""
    user_id = current_user["user_id"]
    repo = WidgetRepository(db)
    
    use_case = CreateWidgetUseCase(repo)
    
    widget = await use_case.update_widget(
        widget_id=widget_id,
        user_id=user_id,
        config=request.config,
        position=request.position,
    )
    
    return WidgetResponse(
        id=widget.id,
        user_id=widget.user_id,
        widget_type=widget.widget_type.value,
        config=widget.config,
        position=widget.position,
        created_at=widget.created_at,
        updated_at=widget.updated_at,
    )


@router.delete("/{widget_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_widget(
    widget_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete widget"""
    user_id = current_user["user_id"]
    repo = WidgetRepository(db)
    
    use_case = CreateWidgetUseCase(repo)
    await use_case.delete_widget(widget_id, user_id)


@router.get("/{widget_id}/data", response_model=WidgetDataResponse)
async def get_widget_data(
    widget_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get widget data"""
    repo = WidgetRepository(db)
    widget = await repo.get_by_id(widget_id)
    
    if not widget or widget.user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Widget not found",
        )
    
    # Get widget data using service
    from src.infrastructure.database.repositories.stock_repository import StockRepository
    from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
    from src.infrastructure.database.repositories.recommendation_repository import RecommendationRepository
    from src.infrastructure.database.repositories.news_repository import NewsRepository
    from src.infrastructure.database.repositories.watchlist_repository import WatchlistRepository
    from src.infrastructure.services.widget_data_service import WidgetDataService

    stock_repo = StockRepository(db)
    analysis_repo = AnalysisRepository(db)
    recommendation_repo = RecommendationRepository(db)
    news_repo = NewsRepository(db)
    watchlist_repo = WatchlistRepository(db)

    widget_service = WidgetDataService(
        stock_repository=stock_repo,
        analysis_repository=analysis_repo,
        recommendation_repository=recommendation_repo,
        news_repository=news_repo,
        watchlist_repository=watchlist_repo,
    )
    
    data = await widget_service.get_widget_data(widget)
    
    return WidgetDataResponse(
        widget_id=widget.id,
        data=data,
        updated_at=widget.updated_at,
    )

