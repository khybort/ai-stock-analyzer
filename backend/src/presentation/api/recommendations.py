"""Recommendation endpoints"""
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dtos.recommendation import (
    RecommendationListResponse,
    RecommendationResponse,
    RecommendationSummaryResponse,
)
from src.application.use_cases.get_recommendations_use_case import GetRecommendationsUseCase
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.presentation.middleware.auth import get_current_user

router = APIRouter()


@router.get("", response_model=RecommendationListResponse)
async def list_recommendations(
    stock_id: Optional[int] = Query(None),
    min_score: Optional[float] = Query(None),
    limit: int = Query(default=10, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """List recommendations for current user"""
    user_id = current_user["user_id"]
    repo = RecommendationRepository(db)
    stock_repo = StockRepository(db)

    use_case = GetRecommendationsUseCase(
        recommendation_repository=repo,
        stock_repository=stock_repo,
    )

    if stock_id:
        recommendations = await use_case.get_stock_recommendations(
            stock_id=stock_id,
            user_id=user_id,
            limit=limit,
        )
    else:
        min_score_decimal = Decimal(str(min_score)) if min_score else None
        recommendations = await use_case.get_user_recommendations(
            user_id=user_id,
            limit=limit,
            min_score=min_score_decimal,
        )

    return RecommendationListResponse(
        recommendations=[
            RecommendationResponse(
                id=r.id,
                stock_id=r.stock_id,
                recommendation_type=r.recommendation_type.value,
                score=r.score,
                reasoning=r.reasoning,
                confidence=r.confidence,
                created_at=r.created_at,
            )
            for r in recommendations
        ],
        total=len(recommendations),
        page=1,
        page_size=limit,
    )


@router.get("/top", response_model=RecommendationListResponse)
async def get_top_recommendations(
    limit: int = Query(default=10, ge=1, le=50),
    min_confidence: Optional[float] = Query(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get top recommendations for current user"""
    user_id = current_user["user_id"]
    repo = RecommendationRepository(db)
    stock_repo = StockRepository(db)

    use_case = GetRecommendationsUseCase(
        recommendation_repository=repo,
        stock_repository=stock_repo,
    )

    min_confidence_decimal = Decimal(str(min_confidence)) if min_confidence else None

    recommendations = await use_case.get_top_recommendations(
        user_id=user_id,
        limit=limit,
        min_confidence=min_confidence_decimal,
    )

    return RecommendationListResponse(
        recommendations=[
            RecommendationResponse(
                id=r.id,
                stock_id=r.stock_id,
                recommendation_type=r.recommendation_type.value,
                score=r.score,
                reasoning=r.reasoning,
                confidence=r.confidence,
                created_at=r.created_at,
            )
            for r in recommendations
        ],
        total=len(recommendations),
        page=1,
        page_size=limit,
    )


@router.get("/summary", response_model=RecommendationSummaryResponse)
async def get_recommendation_summary(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get recommendation summary"""
    user_id = current_user["user_id"]
    repo = RecommendationRepository(db)

    all_recommendations = await repo.get_by_user_id(user_id, limit=100)

    buy_count = len([r for r in all_recommendations if r.is_buy_recommendation()])
    sell_count = len([r for r in all_recommendations if r.is_sell_recommendation()])
    hold_count = len(
        [
            r
            for r in all_recommendations
            if not r.is_buy_recommendation() and not r.is_sell_recommendation()
        ]
    )

    # Calculate average score
    average_score = None
    if all_recommendations:
        total_score = sum(r.score for r in all_recommendations)
        average_score = total_score / len(all_recommendations)

    # Get top recommendations
    top_recommendations = await repo.get_top_recommendations(user_id, limit=5)

    return RecommendationSummaryResponse(
        total_recommendations=len(all_recommendations),
        buy_count=buy_count,
        sell_count=sell_count,
        hold_count=hold_count,
        average_score=average_score,
        top_recommendations=[
            RecommendationResponse(
                id=r.id,
                stock_id=r.stock_id,
                recommendation_type=r.recommendation_type.value,
                score=r.score,
                reasoning=r.reasoning,
                confidence=r.confidence,
                created_at=r.created_at,
            )
            for r in top_recommendations
        ],
    )


@router.get("/{recommendation_id}", response_model=RecommendationResponse)
async def get_recommendation(
    recommendation_id: int,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get recommendation by ID"""
    repo = RecommendationRepository(db)
    recommendation = await repo.get_by_id(recommendation_id)

    if not recommendation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found",
        )

    if recommendation.user_id != current_user["user_id"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this recommendation",
        )

    return RecommendationResponse(
        id=recommendation.id,
        stock_id=recommendation.stock_id,
        recommendation_type=recommendation.recommendation_type.value,
        score=recommendation.score,
        reasoning=recommendation.reasoning,
        confidence=recommendation.confidence,
        created_at=recommendation.created_at,
    )
