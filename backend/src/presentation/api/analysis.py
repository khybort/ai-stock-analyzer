"""Analysis endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.repositories.analysis_repository import IAnalysisRepository
from src.domain.repositories.stock_repository import IStockRepository
from src.domain.services.stock_analysis_service import StockAnalysisService
from src.domain.entities.user_api_key import LLMProvider
from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase
from src.application.dtos.analysis import (
    CreateAnalysisRequest,
    AnalysisResponse,
    AnalysisListResponse,
)
from src.application.dtos.llm import CreateAnalysisWithProviderRequest
from src.presentation.middleware.auth import get_current_user
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter
from src.domain.entities.user_api_key import LLMProvider

router = APIRouter()


@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    request: CreateAnalysisWithProviderRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new analysis"""
    user_id = current_user["user_id"]
    
    analysis_repo = AnalysisRepository(db)
    stock_repo = StockRepository(db)
    api_key_repo = UserAPIKeyRepository(db)
    analysis_service = StockAnalysisService(analysis_repo)
    
    use_case = AnalyzeStockUseCase(
        analysis_repository=analysis_repo,
        stock_repository=stock_repo,
        analysis_service=analysis_service,
        api_key_repository=api_key_repo,
    )
    
    # Determine provider
    provider = None
    if request.provider:
        provider = LLMProvider(request.provider)
    else:
        # Try to get user's default provider or use local
        provider = LLMProvider.LOCAL
    
    # Rate limit check is done in use case, but we can also check here for early feedback
    if provider:
        try:
            await LLMRateLimiter.check_rate_limit(user_id, provider, increment=False)
        except HTTPException:
            # Rate limit exceeded, re-raise
            raise
    
    analysis = await use_case.create_analysis(
        stock_id=request.stock_id,
        user_id=user_id,
        analysis_type=request.analysis_type,
        custom_prompt=request.custom_prompt,
        provider=provider,
        model_name=request.model_name,
    )
    
    return AnalysisResponse(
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


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(
    analysis_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get analysis by ID"""
    repo = AnalysisRepository(db)
    analysis = await repo.get_by_id(analysis_id)
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found",
        )
    
    # Check ownership
    if analysis.user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this analysis",
        )
    
    return AnalysisResponse(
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


@router.get("", response_model=AnalysisListResponse)
async def list_analyses(
    stock_id: Optional[int] = Query(None),
    limit: int = Query(default=10, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List analyses for current user"""
    repo = AnalysisRepository(db)
    user_id = current_user["user_id"]
    
    if stock_id:
        analyses = await repo.get_by_stock_id(stock_id, limit, offset)
        # Filter by user
        analyses = [a for a in analyses if a.user_id == user_id]
    else:
        analyses = await repo.get_by_user_id(user_id, limit, offset)
    
    return AnalysisListResponse(
        analyses=[
            AnalysisResponse(
                id=a.id,
                stock_id=a.stock_id,
                user_id=a.user_id,
                analysis_type=a.analysis_type.value,
                status=a.status.value,
                result=a.result,
                confidence=a.confidence,
                created_at=a.created_at,
                completed_at=a.completed_at,
            )
            for a in analyses
        ],
        total=len(analyses),
        page=(offset // limit) + 1,
        page_size=limit,
    )

