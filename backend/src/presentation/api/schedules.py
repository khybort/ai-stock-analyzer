"""Schedule endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from datetime import datetime
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.application.use_cases.create_schedule_use_case import CreateScheduleUseCase
from src.application.dtos.schedule import (
    CreateScheduleRequest,
    UpdateScheduleRequest,
    ScheduleResponse,
    ScheduleListResponse,
)
from src.presentation.middleware.auth import get_current_user

router = APIRouter()


@router.post("", response_model=ScheduleResponse, status_code=status.HTTP_201_CREATED)
async def create_schedule(
    request: CreateScheduleRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new schedule"""
    user_id = current_user["user_id"]
    
    schedule_repo = ScheduleRepository(db)
    stock_repo = StockRepository(db)
    
    use_case = CreateScheduleUseCase(
        schedule_repository=schedule_repo,
        stock_repository=stock_repo,
    )
    
    schedule = await use_case.execute(
        user_id=user_id,
        stock_id=request.stock_id,
        analysis_type=request.analysis_type,
        frequency=request.frequency,
        next_run=request.next_run,
    )
    
    return ScheduleResponse(
        id=schedule.id,
        user_id=schedule.user_id,
        stock_id=schedule.stock_id,
        analysis_type=schedule.analysis_type,
        frequency=schedule.frequency.value,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        status=schedule.status.value,
        created_at=schedule.created_at,
    )


@router.get("", response_model=ScheduleListResponse)
async def list_schedules(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List schedules for current user"""
    user_id = current_user["user_id"]
    repo = ScheduleRepository(db)
    
    from src.domain.entities.schedule import ScheduleStatus
    
    status_enum = ScheduleStatus(status_filter) if status_filter else None
    
    schedules = await repo.get_by_user_id(user_id, status_enum)
    
    return ScheduleListResponse(
        schedules=[
            ScheduleResponse(
                id=s.id,
                user_id=s.user_id,
                stock_id=s.stock_id,
                analysis_type=s.analysis_type,
                frequency=s.frequency.value,
                next_run=s.next_run,
                last_run=s.last_run,
                status=s.status.value,
                created_at=s.created_at,
            )
            for s in schedules
        ],
        total=len(schedules),
    )


@router.get("/{schedule_id}", response_model=ScheduleResponse)
async def get_schedule(
    schedule_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get schedule by ID"""
    repo = ScheduleRepository(db)
    schedule = await repo.get_by_id(schedule_id)
    
    if not schedule:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Schedule not found",
        )
    
    if schedule.user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this schedule",
        )
    
    return ScheduleResponse(
        id=schedule.id,
        user_id=schedule.user_id,
        stock_id=schedule.stock_id,
        analysis_type=schedule.analysis_type,
        frequency=schedule.frequency.value,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        status=schedule.status.value,
        created_at=schedule.created_at,
    )


@router.put("/{schedule_id}", response_model=ScheduleResponse)
async def update_schedule(
    schedule_id: int,
    request: UpdateScheduleRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update schedule"""
    user_id = current_user["user_id"]
    
    schedule_repo = ScheduleRepository(db)
    stock_repo = StockRepository(db)
    
    use_case = CreateScheduleUseCase(
        schedule_repository=schedule_repo,
        stock_repository=stock_repo,
    )
    
    schedule = await use_case.update_schedule(
        schedule_id=schedule_id,
        user_id=user_id,
        frequency=request.frequency,
        next_run=request.next_run,
        status=request.status,
    )
    
    return ScheduleResponse(
        id=schedule.id,
        user_id=schedule.user_id,
        stock_id=schedule.stock_id,
        analysis_type=schedule.analysis_type,
        frequency=schedule.frequency.value,
        next_run=schedule.next_run,
        last_run=schedule.last_run,
        status=schedule.status.value,
        created_at=schedule.created_at,
    )


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(
    schedule_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete schedule"""
    user_id = current_user["user_id"]
    
    schedule_repo = ScheduleRepository(db)
    stock_repo = StockRepository(db)
    
    use_case = CreateScheduleUseCase(
        schedule_repository=schedule_repo,
        stock_repository=stock_repo,
    )
    
    await use_case.delete_schedule(schedule_id, user_id)

