"""Admin endpoints with role-based access"""
import logging
import uuid
from decimal import Decimal
from typing import List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dtos.analysis import AnalysisResponse
from src.application.dtos.auth import UserResponse
from src.config import settings
from src.domain.entities.user import UserRole
from src.domain.entities.user_api_key import LLMProvider
from src.domain.entities.wallet import TransactionStatus, TransactionType
from src.infrastructure.database.base import get_db
from src.infrastructure.database.models.user import UserModel
from src.infrastructure.database.models.wallet import TransactionModel, WalletModel
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.user_repository import UserRepository
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter
from src.presentation.middleware.role_based_auth import require_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["Admin"])


# Request/Response Models
class AdjustBalanceRequest(BaseModel):
    user_id: int = Field(..., description="User ID to adjust balance")
    amount: Decimal = Field(..., description="Amount to add (positive) or subtract (negative)")
    reason: Optional[str] = Field(None, description="Reason for adjustment")


class UserDetailResponse(BaseModel):
    id: int
    email: str
    role: str
    balance: Optional[Decimal] = None
    total_deposited: Optional[Decimal] = None
    positions_count: int = 0
    analyses_count: int = 0
    created_at: str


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
    paginated_analyses = analyses[offset : offset + limit]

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
    window: str = "24h",
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get system statistics (admin only).

    `window` is a Prometheus range (e.g. "1h", "24h", "7d") used by the LLM
    usage aggregations. Rate limit counters are always hourly (Redis-backed).
    """
    user_repo = UserRepository(db)
    analysis_repo = AnalysisRepository(db)

    total_users = await user_repo.count()
    # Count analyses by counting from a user (simplified - in production add count method)
    from src.domain.entities.analysis import AnalysisStatus

    completed_analyses = await analysis_repo.get_by_status(AnalysisStatus.COMPLETED, limit=10000)
    total_analyses = len(completed_analyses)  # Approximate count

    # Get rate limit statuses for all providers (user-initiated quota counters)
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

    # System-wide LLM usage from Prometheus — captures background tasks
    # (news sentiment, signal enrichment, scheduled scans) that bypass the
    # user-initiated rate limiter.
    llm_usage: dict = {}
    try:
        from src.infrastructure.observability.prometheus_query import get_llm_usage_summary

        llm_usage = await get_llm_usage_summary(window=window)
    except Exception as e:
        llm_usage = {"error": str(e), "window": window}

    return {
        "total_users": total_users,
        "total_analyses": total_analyses,
        "rate_limits": rate_limits,
        "llm_usage": llm_usage,
    }


@router.get("/users/detailed", response_model=List[UserDetailResponse])
async def list_users_detailed(
    limit: int = 50,
    offset: int = 0,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """List all users with wallet and activity details (admin only)"""
    user_repo = UserRepository(db)
    AnalysisRepository(db)
    users = await user_repo.get_all(limit=limit, offset=offset)

    # Optimize: Batch fetch all related data to avoid N+1 queries
    user_ids = [user.id for user in users]

    # Batch fetch wallets
    wallets_result = await db.execute(select(WalletModel).where(WalletModel.user_id.in_(user_ids)))
    wallets = {w.user_id: w for w in wallets_result.scalars().all()}

    # Batch fetch positions count
    from sqlalchemy import func

    from src.infrastructure.database.models.wallet import PositionModel

    positions_result = await db.execute(
        select(PositionModel.user_id, func.count(PositionModel.id).label("count"))
        .where(PositionModel.user_id.in_(user_ids))
        .group_by(PositionModel.user_id)
    )
    positions_count = {row[0]: row[1] for row in positions_result.fetchall()}

    # Batch fetch analyses count
    from src.infrastructure.database.models.analysis import AnalysisModel

    analyses_result = await db.execute(
        select(AnalysisModel.user_id, func.count(AnalysisModel.id).label("count"))
        .where(AnalysisModel.user_id.in_(user_ids))
        .group_by(AnalysisModel.user_id)
    )
    analyses_count = {row[0]: row[1] for row in analyses_result.fetchall()}

    # Build results
    results = []
    for user in users:
        wallet = wallets.get(user.id)
        results.append(
            UserDetailResponse(
                id=user.id,
                email=user.email,
                role=user.role.value,
                balance=wallet.balance if wallet else None,
                total_deposited=wallet.total_deposited if wallet else None,
                positions_count=positions_count.get(user.id, 0),
                analyses_count=analyses_count.get(user.id, 0),
                created_at=user.created_at.isoformat(),
            )
        )

    return results


@router.post("/users/{user_id}/adjust-balance")
async def adjust_user_balance(
    user_id: int,
    request: AdjustBalanceRequest,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Adjust a user's wallet balance (admin only)"""
    # Get user
    user_result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Get or create wallet
    wallet_result = await db.execute(select(WalletModel).where(WalletModel.user_id == user_id))
    wallet = wallet_result.scalar_one_or_none()

    if not wallet:
        wallet = WalletModel(
            user_id=user_id,
            balance=Decimal("0"),
            total_deposited=Decimal("0"),
        )
        db.add(wallet)
        await db.flush()

    # Validate we don't go negative
    new_balance = wallet.balance + request.amount
    if new_balance < 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot set balance below 0. Current: ${wallet.balance}, Adjustment: ${request.amount}",
        )

    # Update balance
    old_balance = wallet.balance
    wallet.balance = new_balance

    # Track in total_deposited if positive
    if request.amount > 0:
        wallet.total_deposited += request.amount

    # Create admin adjustment transaction
    transaction_type = TransactionType.DEPOSIT if request.amount > 0 else TransactionType.WITHDRAWAL
    transaction = TransactionModel(
        wallet_id=wallet.id,
        user_id=user_id,
        transaction_type=transaction_type,
        amount=abs(request.amount),
        status=TransactionStatus.COMPLETED,
        description=f"Admin adjustment: {request.reason or 'No reason provided'}",
        reference_id=f"admin-adj-{uuid.uuid4()}",
    )
    db.add(transaction)

    await db.commit()

    return {
        "success": True,
        "message": f"Balance adjusted for user {user.email}",
        "user_id": user_id,
        "previous_balance": float(old_balance),
        "adjustment": float(request.amount),
        "new_balance": float(new_balance),
        "reason": request.reason,
    }


@router.get("/users/{user_id}/wallet")
async def get_user_wallet(
    user_id: int,
    current_user: dict = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    """Get detailed wallet info for a user (admin only)"""
    # Get user
    user_result = await db.execute(select(UserModel).where(UserModel.id == user_id))
    user = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    # Get wallet
    wallet_result = await db.execute(select(WalletModel).where(WalletModel.user_id == user_id))
    wallet = wallet_result.scalar_one_or_none()

    if not wallet:
        return {
            "user_id": user_id,
            "email": user.email,
            "has_wallet": False,
            "balance": 0,
            "total_deposited": 0,
            "transactions": [],
        }

    # Get recent transactions
    tx_result = await db.execute(
        select(TransactionModel)
        .where(TransactionModel.user_id == user_id)
        .order_by(TransactionModel.created_at.desc())
        .limit(20)
    )
    transactions = tx_result.scalars().all()

    # Get positions
    from src.infrastructure.database.models.wallet import PositionModel

    pos_result = await db.execute(select(PositionModel).where(PositionModel.user_id == user_id))
    positions = pos_result.scalars().all()

    return {
        "user_id": user_id,
        "email": user.email,
        "has_wallet": True,
        "balance": float(wallet.balance),
        "total_deposited": float(wallet.total_deposited),
        "total_withdrawn": float(wallet.total_withdrawn),
        "created_at": wallet.created_at.isoformat(),
        "positions": [
            {
                "symbol": p.stock_symbol,
                "name": p.stock_name,
                "shares": float(p.shares),
                "average_cost": float(p.average_cost),
            }
            for p in positions
        ],
        "recent_transactions": [
            {
                "id": t.id,
                "type": t.transaction_type.value,
                "amount": float(t.amount),
                "stock_symbol": t.stock_symbol,
                "shares": float(t.shares) if t.shares else None,
                "description": t.description,
                "created_at": t.created_at.isoformat(),
            }
            for t in transactions
        ],
    }


@router.get("/llm-metrics", response_class=Response)
async def get_llm_metrics(current_user: dict = Depends(require_admin)):
    """Combined Prometheus metrics from web + celery worker.

    Returns the merged text body so `make llm-summary` (or any Prometheus
    consumer) can parse a single response. Worker metrics are fetched via
    `settings.WORKER_METRICS_URL` over Railway's internal network; if the
    worker is unreachable, web-only metrics are returned with a comment
    line marking the failure so partial data still flows through.
    """
    web_body = generate_latest().decode("utf-8", errors="replace")
    parts: List[str] = [web_body]

    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(settings.WORKER_METRICS_URL)
            if resp.status_code == 200:
                parts.append(resp.text)
            else:
                parts.append(
                    f"# worker_metrics_error: HTTP {resp.status_code} from "
                    f"{settings.WORKER_METRICS_URL}\n"
                )
    except Exception as e:  # pragma: no cover — network failure path
        logger.warning("Could not fetch worker metrics: %s", e)
        parts.append(f"# worker_metrics_error: {type(e).__name__}: {e}\n")

    return Response(content="\n".join(parts), media_type=CONTENT_TYPE_LATEST)


@router.get("/keys-fingerprint")
async def get_keys_fingerprint(current_user: dict = Depends(require_admin)):
    """Return masked previews of provider API keys + Grafana Cloud config.

    Used to verify that production is loading the same credentials you
    have locally. Never returns the full secret — only the first 12 + last
    4 characters and the length, which is enough to fingerprint a key
    against your local `.env` without exposing it in transit/logs.
    """

    def mask(value: Optional[str]) -> Optional[dict]:
        if not value:
            return None
        return {
            "length": len(value),
            "prefix": value[:12],
            "suffix": value[-4:] if len(value) > 16 else "",
        }

    return {
        "anthropic_api_key": mask(settings.ANTHROPIC_API_KEY),
        "openai_api_key": mask(settings.OPENAI_API_KEY),
        "gemini_api_key": mask(settings.GEMINI_API_KEY),
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.LLM_MODEL,
        "stock_data_provider": settings.STOCK_DATA_PROVIDER,
        "grafana_cloud": {
            "configured": bool(
                settings.GRAFANA_CLOUD_REMOTE_WRITE_URL
                and settings.GRAFANA_CLOUD_USERNAME
                and settings.GRAFANA_CLOUD_API_KEY
            ),
            "remote_write_url": settings.GRAFANA_CLOUD_REMOTE_WRITE_URL,
            "username": settings.GRAFANA_CLOUD_USERNAME,
            "api_key": mask(settings.GRAFANA_CLOUD_API_KEY),
        },
    }
