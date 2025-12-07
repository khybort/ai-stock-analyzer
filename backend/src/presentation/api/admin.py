"""Admin endpoints with role-based access"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter
from src.domain.entities.user_api_key import LLMProvider
from src.domain.entities.user import UserRole
from src.presentation.middleware.role_based_auth import require_admin, require_premium
from src.application.dtos.auth import UserResponse
from src.application.dtos.analysis import AnalysisResponse

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", response_model=List[UserResponse])
async def list_users(
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users (admin only)"""
    user_repo = UserRepository(db)
    users = await user_repo.get_all(limit=limit, offset=offset)
    
    return [
        UserResponse(
            id=user.id,
            email=user.email,
            role=user.role.value,
            created_at=user.created_at,
        )
        for user in users
    ]


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: int,
    new_role: UserRole,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Update user role (admin only)"""
    user_repo = UserRepository(db)
    user = await user_repo.get_by_id(user_id)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )
    
    user.update_role(new_role)
    updated_user = await user_repo.update(user)
    
    return {
        "message": "User role updated",
        "user_id": updated_user.id,
        "new_role": updated_user.role.value,
    }


@router.get("/rate-limits/{provider}", response_model=dict)
async def get_rate_limit_status(
    provider: str,
    user_id: int = None,
    current_user: dict = Depends(require_admin),
):
    """Get rate limit status for a provider (admin only)"""
    try:
        provider_enum = LLMProvider(provider)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid provider: {provider}",
        )
    
    if user_id:
        status_data = await LLMRateLimiter.get_rate_limit_status(user_id, provider_enum)
    else:
        # Get global provider status
        status_data = await LLMRateLimiter.get_rate_limit_status(0, provider_enum)
        # Remove user-specific fields
        status_data.pop("user_limit", None)
        status_data.pop("user_used", None)
        status_data.pop("user_remaining", None)
    
    return status_data


@router.post("/rate-limits/reset")
async def reset_rate_limits(
    provider: str = None,
    user_id: int = None,
    current_user: dict = Depends(require_admin),
):
    """Reset rate limits (admin only)"""
    provider_enum = None
    if provider:
        try:
            provider_enum = LLMProvider(provider)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid provider: {provider}",
            )
    
    await LLMRateLimiter.reset_rate_limit(user_id, provider_enum)
    
    return {
        "message": "Rate limits reset",
        "provider": provider,
        "user_id": user_id,
    }


@router.get("/analyses", response_model=List[AnalysisResponse])
async def list_all_analyses(
    limit: int = 100,
    offset: int = 0,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all analyses (admin only)"""
    analysis_repo = AnalysisRepository(db)
    # Get all analyses by getting from all users (simplified approach)
    # In production, you might want a dedicated get_all method
    from src.domain.entities.analysis import AnalysisStatus
    analyses = await analysis_repo.get_by_status(
        status=AnalysisStatus.COMPLETED,  # Get completed analyses
        limit=limit * 2,  # Get more to account for offset
    )
    
    # Apply offset manually (in production, add pagination to repository)
    paginated_analyses = analyses[offset:offset + limit]
    
    return [
        AnalysisResponse(
            id=analysis.id,
            stock_id=analysis.stock_id,
            user_id=analysis.user_id,
            analysis_type=analysis.analysis_type.value,
            status=analysis.status.value,
            result=analysis.result,
            confidence=analysis.confidence,
            created_at=analysis.created_at,
            completed_at=analysis.completed_at,
        )
        for analysis in paginated_analyses
    ]


@router.get("/stats")
async def get_system_stats(
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get system statistics (admin only)"""
    user_repo = UserRepository(db)
    analysis_repo = AnalysisRepository(db)
    
    total_users = await user_repo.count()
    # Count analyses by counting from a user (simplified - in production add count method)
    from src.domain.entities.analysis import AnalysisStatus
    completed_analyses = await analysis_repo.get_by_status(AnalysisStatus.COMPLETED, limit=10000)
    total_analyses = len(completed_analyses)  # Approximate count
    
    # Get rate limit statuses for all providers
    rate_limits = {}
    for provider in LLMProvider:
        try:
            status_data = await LLMRateLimiter.get_rate_limit_status(0, provider)
            rate_limits[provider.value] = {
                "limit": status_data["provider_limit"],
                "used": status_data["provider_used"],
                "remaining": status_data["provider_remaining"],
            }
        except Exception as e:
            rate_limits[provider.value] = {"error": str(e)}
    
    return {
        "total_users": total_users,
        "total_analyses": total_analyses,
        "rate_limits": rate_limits,
    }

