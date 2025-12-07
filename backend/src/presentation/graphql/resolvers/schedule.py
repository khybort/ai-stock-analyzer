"""
GraphQL Schedule Resolvers
"""
from typing import Optional, List
from strawberry.types import Info
import strawberry

from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.application.use_cases.create_schedule_use_case import CreateScheduleUseCase
from src.domain.entities.schedule import ScheduleStatus
from src.presentation.graphql.types.schedule import ScheduleType, ScheduleFrequencyEnum, ScheduleStatusEnum
from src.presentation.graphql.inputs.schedule import CreateScheduleInput, UpdateScheduleInput
from src.presentation.graphql.middleware.auth import authenticate_graphql_request


@strawberry.type
class ScheduleResolver:
    """Schedule GraphQL resolver"""
    
    @strawberry.field
    async def get_schedule(
        self,
        id: int,
        info: Info = None,
    ) -> Optional[ScheduleType]:
        """Get schedule by ID"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        repo = ScheduleRepository(db)
        schedule = await repo.get_by_id(id)
        
        if not schedule:
            return None
        
        if schedule.user_id != current_user["user_id"]:
            raise ValueError("Not authorized to view this schedule")
        
        return ScheduleType(
            id=schedule.id,
            user_id=schedule.user_id,
            stock_id=schedule.stock_id,
            analysis_type=schedule.analysis_type,
            frequency=ScheduleFrequencyEnum(schedule.frequency.value),
            status=ScheduleStatusEnum(schedule.status.value),
            next_run_at=schedule.next_run,
            last_run_at=schedule.last_run,
            created_at=schedule.created_at,
            updated_at=getattr(schedule, 'updated_at', None),
        )
    
    @strawberry.field
    async def list_schedules(
        self,
        status: Optional[str] = None,
        limit: Optional[int] = 10,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[ScheduleType]:
        """List schedules"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        repo = ScheduleRepository(db)
        
        status_enum = ScheduleStatus(status) if status else None
        schedules = await repo.get_by_user_id(current_user["user_id"], status_enum)
        
        return [
            ScheduleType(
                id=s.id,
                user_id=s.user_id,
                stock_id=s.stock_id,
                analysis_type=s.analysis_type,
                frequency=ScheduleFrequencyEnum(s.frequency.value),
                status=ScheduleStatusEnum(s.status.value),
                next_run_at=s.next_run,
                last_run_at=s.last_run,
                created_at=s.created_at,
                updated_at=getattr(s, 'updated_at', None),
            )
            for s in schedules[offset or 0:(offset or 0) + (limit or 10)]
        ]
    
    @strawberry.mutation
    async def create_schedule(
        self,
        input: CreateScheduleInput,
        info: Info = None,
    ) -> ScheduleType:
        """Create a new schedule"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        
        schedule_repo = ScheduleRepository(db)
        stock_repo = StockRepository(db)
        
        use_case = CreateScheduleUseCase(
            schedule_repository=schedule_repo,
            stock_repository=stock_repo,
        )
        
        schedule = await use_case.execute(
            user_id=user_id,
            stock_id=input.stock_id,
            analysis_type=input.analysis_type,
            frequency=input.frequency,
            next_run=None,
        )
        
        return ScheduleType(
            id=schedule.id,
            user_id=schedule.user_id,
            stock_id=schedule.stock_id,
            analysis_type=schedule.analysis_type,
            frequency=ScheduleFrequencyEnum(schedule.frequency.value),
            status=ScheduleStatusEnum(schedule.status.value),
            next_run_at=schedule.next_run,
            last_run_at=schedule.last_run,
            created_at=schedule.created_at,
            updated_at=getattr(schedule, 'updated_at', None),
        )
    
    @strawberry.mutation
    async def update_schedule(
        self,
        id: int,
        input: UpdateScheduleInput,
        info: Info = None,
    ) -> ScheduleType:
        """Update schedule"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        
        schedule_repo = ScheduleRepository(db)
        stock_repo = StockRepository(db)
        
        use_case = CreateScheduleUseCase(
            schedule_repository=schedule_repo,
            stock_repository=stock_repo,
        )
        
        status_enum = ScheduleStatus(input.status) if input.status else None
        
        schedule = await use_case.update_schedule(
            schedule_id=id,
            user_id=user_id,
            frequency=input.frequency,
            next_run=None,
            status=status_enum,
        )
        
        return ScheduleType(
            id=schedule.id,
            user_id=schedule.user_id,
            stock_id=schedule.stock_id,
            analysis_type=schedule.analysis_type,
            frequency=ScheduleFrequencyEnum(schedule.frequency.value),
            status=ScheduleStatusEnum(schedule.status.value),
            next_run_at=schedule.next_run,
            last_run_at=schedule.last_run,
            created_at=schedule.created_at,
            updated_at=getattr(schedule, 'updated_at', None),
        )
    
    @strawberry.mutation
    async def delete_schedule(
        self,
        id: int,
        info: Info = None,
    ) -> bool:
        """Delete schedule"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        
        schedule_repo = ScheduleRepository(db)
        stock_repo = StockRepository(db)
        
        use_case = CreateScheduleUseCase(
            schedule_repository=schedule_repo,
            stock_repository=stock_repo,
        )
        
        await use_case.delete_schedule(id, user_id)
        return True
    
    @strawberry.mutation
    async def toggle_schedule(
        self,
        id: int,
        info: Info = None,
    ) -> ScheduleType:
        """Toggle schedule active/inactive"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        user_id = current_user["user_id"]
        
        schedule_repo = ScheduleRepository(db)
        schedule = await schedule_repo.get_by_id(id)
        
        if not schedule or schedule.user_id != user_id:
            raise ValueError("Schedule not found or not authorized")
        
        # Toggle status
        if schedule.status == ScheduleStatus.ACTIVE:
            schedule.status = ScheduleStatus.INACTIVE
        else:
            schedule.status = ScheduleStatus.ACTIVE
        
        updated = await schedule_repo.update(schedule)
        
        return ScheduleType(
            id=updated.id,
            user_id=updated.user_id,
            stock_id=updated.stock_id,
            analysis_type=updated.analysis_type,
            frequency=ScheduleFrequencyEnum(updated.frequency.value),
            status=ScheduleStatusEnum(updated.status.value),
            next_run_at=updated.next_run,
            last_run_at=updated.last_run,
            created_at=updated.created_at,
            updated_at=getattr(updated, 'updated_at', None),
        )

