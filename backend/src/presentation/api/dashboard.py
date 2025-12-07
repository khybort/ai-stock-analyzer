"""Dashboard endpoints"""
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database.base import get_db
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.recommendation_repository import RecommendationRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.application.dtos.dashboard import (
    DashboardSummaryResponse,
    DashboardStatsResponse,
    MarketTrendsResponse,
)
from src.application.dtos.recommendation import RecommendationResponse
from src.presentation.middleware.auth import get_current_user
from datetime import datetime, timedelta

router = APIRouter()


@router.get("/summary", response_model=DashboardSummaryResponse)
async def get_dashboard_summary(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get dashboard summary"""
    user_id = current_user["user_id"]
    
    widget_repo = WidgetRepository(db)
    analysis_repo = AnalysisRepository(db)
    schedule_repo = ScheduleRepository(db)
    recommendation_repo = RecommendationRepository(db)
    
    # Get widget count (as proxy for watched stocks)
    widgets = await widget_repo.get_by_user_id(user_id)
    total_watched_stocks = len(set(w.get_stock_symbol() for w in widgets if w.get_stock_symbol()))
    
    # Get analysis counts
    from src.domain.entities.analysis import AnalysisStatus
    all_analyses = await analysis_repo.get_by_user_id(user_id, limit=1000, offset=0)
    total_analyses = len(all_analyses)
    pending_analyses = len([a for a in all_analyses if a.status == AnalysisStatus.PENDING])
    
    # Get active schedules
    from src.domain.entities.schedule import ScheduleStatus
    schedules = await schedule_repo.get_by_user_id(user_id, ScheduleStatus.ACTIVE)
    active_schedules = len(schedules)
    
    # Get latest recommendations
    recommendations = await recommendation_repo.get_top_recommendations(user_id, limit=5)
    
    return DashboardSummaryResponse(
        total_watched_stocks=total_watched_stocks,
        total_analyses=total_analyses,
        pending_analyses=pending_analyses,
        active_schedules=active_schedules,
        latest_recommendations=[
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
    )


@router.get("/stats", response_model=DashboardStatsResponse)
async def get_dashboard_stats(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get dashboard statistics"""
    user_id = current_user["user_id"]
    
    analysis_repo = AnalysisRepository(db)
    recommendation_repo = RecommendationRepository(db)
    
    # Get all analyses
    all_analyses = await analysis_repo.get_by_user_id(user_id, limit=1000, offset=0)
    
    # Calculate stats
    from datetime import datetime, timedelta
    today = datetime.utcnow().date()
    analyses_today = len([
        a for a in all_analyses
        if a.created_at.date() == today
    ])
    
    # Calculate average confidence
    completed_analyses = [a for a in all_analyses if a.confidence is not None]
    average_confidence = None
    if completed_analyses:
        from decimal import Decimal
        total_confidence = sum(a.confidence for a in completed_analyses)
        average_confidence = total_confidence / len(completed_analyses)
    
    # Get top performing stocks (by recommendation score)
    top_recommendations = await recommendation_repo.get_top_recommendations(user_id, limit=5)
    top_performing_stocks = [
        {
            "stock_id": r.stock_id,
            "score": float(r.score),
            "recommendation": r.recommendation_type.value,
        }
        for r in top_recommendations
    ]
    
    # Recent activity (last 10 analyses)
    recent_activity = [
        {
            "type": "analysis",
            "id": a.id,
            "stock_id": a.stock_id,
            "status": a.status.value,
            "created_at": a.created_at.isoformat(),
        }
        for a in all_analyses[:10]
    ]
    
    return DashboardStatsResponse(
        total_stocks=len(set(a.stock_id for a in all_analyses)),
        total_analyses=len(all_analyses),
        analyses_today=analyses_today,
        average_confidence=average_confidence,
        top_performing_stocks=top_performing_stocks,
        recent_activity=recent_activity,
    )


@router.get("/market-trends", response_model=MarketTrendsResponse)
async def get_market_trends(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get market trends"""
    user_id = current_user["user_id"]
    
    recommendation_repo = RecommendationRepository(db)
    
    # Get all recommendations
    all_recommendations = await recommendation_repo.get_by_user_id(user_id, limit=100)
    
    # Calculate overall sentiment
    buy_count = len([r for r in all_recommendations if r.is_buy_recommendation()])
    sell_count = len([r for r in all_recommendations if r.is_sell_recommendation()])
    
    if buy_count > sell_count:
        overall_sentiment = "bullish"
    elif sell_count > buy_count:
        overall_sentiment = "bearish"
    else:
        overall_sentiment = "neutral"
    
    # Get trending stocks (by recent recommendations)
    trending_stocks = [
        {
            "stock_id": r.stock_id,
            "score": float(r.score),
            "recommendation": r.recommendation_type.value,
        }
        for r in all_recommendations[:10]
    ]
    
    # Market indicators (simplified)
    market_indicators = {
        "total_recommendations": len(all_recommendations),
        "buy_ratio": buy_count / len(all_recommendations) if all_recommendations else 0,
        "sell_ratio": sell_count / len(all_recommendations) if all_recommendations else 0,
    }
    
    # Sector performance (placeholder - would need stock sector data)
    sector_performance = {}
    
    return MarketTrendsResponse(
        overall_sentiment=overall_sentiment,
        trending_stocks=trending_stocks,
        market_indicators=market_indicators,
        sector_performance=sector_performance,
    )

