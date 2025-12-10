"""Analysis endpoints"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
import logging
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

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("", response_model=AnalysisResponse, status_code=status.HTTP_201_CREATED)
async def create_analysis(
    request: CreateAnalysisWithProviderRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a new analysis - supports both stock_id and symbol"""
    user_id = current_user["user_id"]

    analysis_repo = AnalysisRepository(db)
    stock_repo = StockRepository(db)
    api_key_repo = UserAPIKeyRepository(db)
    analysis_service = StockAnalysisService(analysis_repo)

    # Resolve stock_id from symbol if needed
    stock_id = request.stock_id
    if not stock_id and request.symbol:
        # Try to find stock by symbol
        from src.domain.value_objects.symbol import Symbol
        symbol_obj = Symbol(request.symbol.upper())
        stock = await stock_repo.get_by_symbol(symbol_obj)
        if stock:
            stock_id = stock.id
        else:
            # Create stock from Yahoo Finance data
            from src.infrastructure.external.yahoo_finance import YahooFinanceClient
            yf_client = YahooFinanceClient()
            stock_info = await yf_client.get_stock_info(request.symbol.upper())
            if not stock_info:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Stock '{request.symbol}' not found"
                )
            # Create stock entity
            from src.domain.entities.stock import Stock
            from src.domain.value_objects.symbol import Symbol
            
            symbol_obj = Symbol(request.symbol.upper())
            new_stock = Stock(
                id=None,
                symbol=symbol_obj.value,
                name=stock_info.get('name', request.symbol.upper()),
                exchange=stock_info.get('exchange', ''),
                sector=stock_info.get('sector'),
                industry=stock_info.get('industry'),
            )
            created_stock = await stock_repo.create(new_stock)
            stock_id = created_stock.id

    if not stock_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Either stock_id or symbol must be provided"
        )

    use_case = AnalyzeStockUseCase(
        analysis_repository=analysis_repo,
        stock_repository=stock_repo,
        analysis_service=analysis_service,
        api_key_repository=api_key_repo,
    )

    # Determine provider
    provider = None
    model_name = request.model_name
    
    if request.provider:
        provider = LLMProvider(request.provider)
        # If provider is specified, verify API key exists (unless LOCAL)
        if provider != LLMProvider.LOCAL:
            user_key = await api_key_repo.get_by_user_and_provider(user_id, provider)
            if not user_key:
                # If no API key found, try to find best available provider
                logger.warning(f"User {user_id} requested {provider} but no active API key found. Finding best available provider...")
                provider = None  # Will trigger fallback logic below
    else:
        # No provider specified - find best available provider
        provider = None
    
    # If provider not determined yet, find best available provider
    if not provider:
        # Priority order: GEMINI > OPENAI > ANTHROPIC > LOCAL
        provider_priority = [
            LLMProvider.GEMINI,
            LLMProvider.OPENAI,
            LLMProvider.ANTHROPIC,
            LLMProvider.LOCAL,
        ]
        
        for preferred_provider in provider_priority:
            if preferred_provider == LLMProvider.LOCAL:
                # LOCAL is always available
                provider = LLMProvider.LOCAL
                break
            else:
                # Check if user has active API key for this provider
                user_key = await api_key_repo.get_by_user_and_provider(user_id, preferred_provider)
                if user_key:
                    provider = preferred_provider
                    # Use the model from API key if no model_name specified
                    if not model_name and user_key.model_name:
                        model_name = user_key.model_name
                    break
        
        # Fallback to LOCAL if nothing found (shouldn't happen, but safety check)
        if not provider:
            provider = LLMProvider.LOCAL

    # Rate limit check is done in use case, but we can also check here for early feedback
    if provider:
        try:
            await LLMRateLimiter.check_rate_limit(user_id, provider, increment=False)
        except HTTPException:
            # Rate limit exceeded, re-raise
            raise

    try:
        analysis = await use_case.create_analysis(
            stock_id=stock_id,
            user_id=user_id,
            analysis_type=request.analysis_type,
            custom_prompt=request.custom_prompt,
            provider=provider,
            model_name=model_name,  # Use the determined model_name (may be from API key)
        )
    except ValueError as e:
        error_msg = str(e)
        if "not found" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=error_msg
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_msg
        )
    except HTTPException:
        # Re-raise HTTP exceptions (e.g., rate limit)
        raise
    except Exception as e:
        logger.exception(f"Unexpected error creating analysis for user {user_id}, stock {stock_id}")
        
        error_msg = str(e)
        # Provide more specific error messages
        if "rate limit" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please try again later."
            )
        elif "api key" in error_msg.lower() or "authentication" in error_msg.lower():
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or missing API key. Please configure your API keys in Settings."
            )
        
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create analysis. Please try again later."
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

