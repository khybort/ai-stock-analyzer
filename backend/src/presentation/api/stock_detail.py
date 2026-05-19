"""Stock detail endpoint - Real-time data, analysis, and recommendation"""
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect, status
from jose import JWTError, jwt
from sqlalchemy.ext.asyncio import AsyncSession

from src.application.dtos.analysis import AnalysisResponse
from src.application.dtos.recommendation import RecommendationResponse
from src.application.dtos.stock import StockPriceResponse, StockResponse
from src.application.dtos.stock_detail import (
    AutomationStatus,
    StockDetailResponse,
    StockSearchDetailRequest,
)
from src.config import settings
from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.database.base import AsyncSessionLocal, get_db
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.external.stock_data_factory import get_stock_data_client
from src.infrastructure.services.real_time_stock_service import real_time_stock_service
from src.presentation.middleware.auth import get_current_user
from src.presentation.websocket.manager import manager

router = APIRouter()


@router.get("/{symbol}/detail", response_model=StockDetailResponse)
async def get_stock_detail(
    symbol: str,
    include_analysis: bool = Query(default=True),
    include_recommendation: bool = Query(default=True),
    include_history: bool = Query(default=True),
    history_period: str = Query(default="1mo", pattern="^(1d|5d|1mo|3mo|6mo|1y)$"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get complete stock detail with real-time data, analysis, and recommendation"""
    user_id = current_user["user_id"]

    # Check cache first (optional - continue if cache unavailable)
    cache_key = f"stock_detail:{symbol}:{user_id}"
    try:
        cached = await cache.get(cache_key)
        if cached:
            return StockDetailResponse(**cached)
    except Exception:
        pass  # Cache unavailable, continue without it

    stock_repo = StockRepository(db)
    analysis_repo = AnalysisRepository(db)
    recommendation_repo = RecommendationRepository(db)
    yahoo_client = get_stock_data_client()

    # Get or create stock
    from src.domain.value_objects.symbol import Symbol

    symbol_obj = Symbol(symbol)
    stock = await stock_repo.get_by_symbol(symbol_obj)

    if not stock:
        # Fetch from Yahoo Finance and create
        info = await yahoo_client.get_stock_info(symbol)
        if not info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Stock {symbol} not found",
            )
        stock = yahoo_client.to_stock_entity(symbol, info)
        stock = await stock_repo.create(stock)

    # Get current price (real-time) - optional, continue without if unavailable
    price_data = await yahoo_client.get_current_price(symbol)
    current_price_response = None

    if price_data:
        # Save price to database
        price_entity = yahoo_client.to_stock_price_entity(stock.id, price_data)
        await stock_repo.add_price(price_entity)

        current_price_response = StockPriceResponse(
            stock_id=stock.id,
            price=Decimal(str(price_data["price"])),
            volume=price_data["volume"],
            timestamp=price_data["timestamp"],
            open_price=Decimal(str(price_data.get("open", price_data["price"]))),
            high_price=Decimal(str(price_data.get("high", price_data["price"]))),
            low_price=Decimal(str(price_data.get("low", price_data["price"]))),
            close_price=Decimal(str(price_data.get("close", price_data["price"]))),
        )

    # Calculate 24h change
    from src.domain.value_objects.time_range import TimeRange

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=1)
    time_range = TimeRange(start_time, end_time)

    historical_prices = await stock_repo.get_prices_in_range(stock.id, time_range)
    price_change_24h = None
    price_change_percent_24h = None

    if price_data and historical_prices and len(historical_prices) > 1:
        first_price = historical_prices[0].price
        current_price = Decimal(str(price_data["price"]))
        price_change_24h = current_price - first_price
        if first_price > 0:
            price_change_percent_24h = (price_change_24h / first_price) * 100

    # Get latest analysis (user's latest analysis)
    latest_analysis = None
    all_analyses = []
    if include_analysis:
        from src.domain.entities.analysis import AnalysisType

        # Get user's analyses for this stock
        user_analyses = await analysis_repo.get_by_user_id(user_id, limit=100, offset=0)
        user_stock_analyses = [a for a in user_analyses if a.stock_id == stock.id]

        if user_stock_analyses:
            # Get latest analysis
            latest_analysis_entity = max(user_stock_analyses, key=lambda x: x.created_at)

            latest_analysis = AnalysisResponse(
                id=latest_analysis_entity.id,
                stock_id=latest_analysis_entity.stock_id,
                user_id=latest_analysis_entity.user_id,
                analysis_type=latest_analysis_entity.analysis_type.value,
                status=latest_analysis_entity.status.value,
                result=latest_analysis_entity.result,
                confidence=latest_analysis_entity.confidence,
                created_at=latest_analysis_entity.created_at,
                completed_at=latest_analysis_entity.completed_at,
            )

            # Get all analyses for this stock (user's analyses)
            all_analyses = [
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
                for a in sorted(user_stock_analyses, key=lambda x: x.created_at, reverse=True)[:10]
            ]

    # Get latest recommendation
    latest_recommendation = None
    all_recommendations = []
    if include_recommendation:
        latest_rec_entity = await recommendation_repo.get_latest_by_stock(
            stock.id,
            user_id,
        )

        if latest_rec_entity:
            latest_recommendation = RecommendationResponse(
                id=latest_rec_entity.id,
                stock_id=latest_rec_entity.stock_id,
                recommendation_type=latest_rec_entity.recommendation_type.value,
                score=latest_rec_entity.score,
                reasoning=latest_rec_entity.reasoning,
                confidence=latest_rec_entity.confidence,
                created_at=latest_rec_entity.created_at,
            )

        # Get all recommendations for this stock
        recommendations = await recommendation_repo.get_by_stock_id(
            stock.id,
            user_id,
            limit=10,
        )
        all_recommendations = [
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
        ]

    # Get historical prices
    historical_data = []
    if include_history:
        history = await yahoo_client.get_historical_data(symbol, history_period, "1d")
        if history:
            historical_data = history

    # Get market data (additional info)
    market_data = {
        "volume": price_data.get("volume", 0) if price_data else 0,
        "market_cap": None,  # Would need to fetch from Yahoo
        "pe_ratio": None,
    }

    # USER-FOCUSED AUTOMATION: Auto-trigger analysis if user has no analysis for this stock
    automation_status = None
    if not all_analyses:
        try:
            from src.infrastructure.scheduler.tasks import auto_analyze_stock

            # Trigger background task to create first analysis
            auto_analyze_stock.delay(stock.id, user_id, stock.symbol)
            automation_status = AutomationStatus(
                auto_analysis_started=True,
                analysis_pending=True,
                message="We're automatically generating your first analysis. This may take a few moments.",
            )
        except Exception as e:
            # Don't fail the request if automation fails
            import logging

            logging.getLogger(__name__).warning(f"Auto-analyze trigger failed: {e}")

    # USER-FOCUSED AUTOMATION: Refresh news in the background if we have none
    # in the last hour. Debounce window prevents thrashing on rapid reloads.
    try:
        from src.infrastructure.database.repositories.news_repository import NewsRepository
        from src.infrastructure.scheduler.tasks import fetch_news_for_symbol

        news_repo = NewsRepository(db)
        recent_news = await news_repo.get_for_stock_ids(
            [stock.id], limit=1, since=datetime.utcnow() - timedelta(hours=1)
        )
        if not recent_news:
            fetch_news_for_symbol.delay(stock.symbol, include_brave=True)
    except Exception as e:
        import logging

        logging.getLogger(__name__).warning(f"News fetch trigger failed: {e}")

    # Build response
    response = StockDetailResponse(
        stock=StockResponse(
            id=stock.id,
            symbol=stock.symbol,
            name=stock.name,
            exchange=stock.exchange,
            sector=stock.sector,
            industry=stock.industry,
            created_at=stock.created_at,
        ),
        current_price=current_price_response,  # May be None if price data unavailable
        price_change_24h=price_change_24h,
        price_change_percent_24h=price_change_percent_24h,
        latest_analysis=latest_analysis,
        latest_recommendation=latest_recommendation,
        all_analyses=all_analyses,
        all_recommendations=all_recommendations,
        historical_prices=historical_data,
        market_data=market_data,
        updated_at=datetime.utcnow(),
        automation_status=automation_status,
    )

    # Cache for 1 minute (optional - continue if cache unavailable)
    try:
        await cache.set(cache_key, response.dict(), ttl=60)
    except Exception:
        pass  # Cache unavailable, continue without it

    # Start tracking this symbol for real-time updates
    await real_time_stock_service.start_tracking([symbol])

    return response


@router.websocket("/{symbol}/detail/stream")
async def stock_detail_stream(
    websocket: WebSocket,
    symbol: str,
    token: str = None,
):
    """Real-time stream for stock detail page"""
    if not token:
        await websocket.close(code=1008, reason="Token required")
        return

    try:
        # Verify token
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        user_id = payload.get("sub")

        if not user_id:
            await websocket.close(code=1008, reason="Invalid token")
            return

        # Connect
        await manager.connect(websocket, user_id)

        # Send initial data
        async with AsyncSessionLocal() as session:
            from src.domain.value_objects.symbol import Symbol
            from src.infrastructure.database.repositories.analysis_repository import (
                AnalysisRepository,
            )
            from src.infrastructure.database.repositories.recommendation_repository import (
                RecommendationRepository,
            )
            from src.infrastructure.database.repositories.stock_repository import StockRepository
            from src.infrastructure.external.stock_data_factory import get_stock_data_client

            stock_repo = StockRepository(session)
            analysis_repo = AnalysisRepository(session)
            recommendation_repo = RecommendationRepository(session)
            yahoo_client = get_stock_data_client()

            # Get stock
            symbol_obj = Symbol(symbol)
            stock = await stock_repo.get_by_symbol(symbol_obj)

            if not stock:
                await websocket.close(code=1008, reason=f"Stock {symbol} not found")
                return

            # Get current price
            price_data = await yahoo_client.get_current_price(symbol)
            if price_data:
                await websocket.send_json(
                    {
                        "type": "price_update",
                        "symbol": symbol,
                        "data": {
                            "price": price_data["price"],
                            "volume": price_data["volume"],
                            "timestamp": price_data["timestamp"].isoformat(),
                        },
                    }
                )

            # Get latest analysis
            from src.domain.entities.analysis import AnalysisType

            latest_analysis = await analysis_repo.get_latest_by_stock(
                stock.id,
                AnalysisType.COMPREHENSIVE,
            )
            if latest_analysis and latest_analysis.is_completed():
                await websocket.send_json(
                    {
                        "type": "analysis_update",
                        "symbol": symbol,
                        "data": {
                            "id": latest_analysis.id,
                            "result": latest_analysis.result,
                            "confidence": float(latest_analysis.confidence)
                            if latest_analysis.confidence
                            else None,
                        },
                    }
                )

            # Get latest recommendation
            latest_recommendation = await recommendation_repo.get_latest_by_stock(
                stock.id,
                user_id,
            )
            if latest_recommendation:
                await websocket.send_json(
                    {
                        "type": "recommendation_update",
                        "symbol": symbol,
                        "data": {
                            "id": latest_recommendation.id,
                            "type": latest_recommendation.recommendation_type.value,
                            "score": float(latest_recommendation.score),
                            "reasoning": latest_recommendation.reasoning,
                        },
                    }
                )

        # Start tracking
        await real_time_stock_service.start_tracking([symbol])

        # Keep connection alive and send updates
        while True:
            try:
                # Wait for client message or timeout
                try:
                    data = await asyncio.wait_for(websocket.receive_json(), timeout=30.0)
                    # Handle client messages if needed
                except asyncio.TimeoutError:
                    # Send periodic price update
                    async with AsyncSessionLocal() as session:
                        from src.infrastructure.external.stock_data_factory import (
                            get_stock_data_client,
                        )

                        yahoo_client = get_stock_data_client()
                        price_data = await yahoo_client.get_current_price(symbol)

                        if price_data:
                            await websocket.send_json(
                                {
                                    "type": "price_update",
                                    "symbol": symbol,
                                    "data": {
                                        "price": price_data["price"],
                                        "volume": price_data["volume"],
                                        "timestamp": price_data["timestamp"].isoformat(),
                                    },
                                }
                            )
            except WebSocketDisconnect:
                break

    except JWTError:
        await websocket.close(code=1008, reason="Invalid token")
    except Exception as e:
        await websocket.close(code=1011, reason=f"Server error: {str(e)}")
    finally:
        manager.disconnect(websocket)
        await real_time_stock_service.stop_tracking(symbol)
