"""
GraphQL Analysis Resolvers
"""
from typing import Optional, List, AsyncIterator
from strawberry.types import Info
import strawberry

from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.services.stock_analysis_service import StockAnalysisService
from src.domain.entities.user_api_key import LLMProvider
from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter
from src.presentation.graphql.types.analysis import AnalysisType, AnalysisStatusEnum, AnalysisTypeEnum
from src.presentation.graphql.inputs.analysis import CreateAnalysisInput, CreateAnalysisWithProviderInput
from src.presentation.graphql.middleware.auth import authenticate_graphql_request


@strawberry.type
class AnalysisResolver:
    """Analysis GraphQL resolver"""
    
    @strawberry.field
    async def get_analysis(
        self,
        id: int,
        info: Info = None,
    ) -> Optional[AnalysisType]:
        """Get analysis by ID"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        repo = AnalysisRepository(db)
        analysis = await repo.get_by_id(id)
        
        if not analysis:
            return None
        
        # Check ownership
        if analysis.user_id != current_user["user_id"]:
            raise ValueError("Not authorized to view this analysis")
        
        return AnalysisType(
            id=analysis.id,
            stock_id=analysis.stock_id,
            user_id=analysis.user_id,
            analysis_type=AnalysisTypeEnum(analysis.analysis_type.value),
            prompt=analysis.prompt,
            result=analysis.result,
            confidence=analysis.confidence,
            status=AnalysisStatusEnum(analysis.status.value),
            provider=getattr(analysis, 'provider', None),
            model_name=getattr(analysis, 'model_name', None),
            created_at=analysis.created_at,
            completed_at=analysis.completed_at,
        )
    
    @strawberry.field
    async def list_analyses(
        self,
        stock_id: Optional[int] = None,
        limit: Optional[int] = 10,
        offset: Optional[int] = 0,
        info: Info = None,
    ) -> List[AnalysisType]:
        """List analyses"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
        repo = AnalysisRepository(db)
        analyses = await repo.get_by_user_id(
            current_user["user_id"],
            stock_id=stock_id,
            limit=limit or 10,
            offset=offset or 0,
        )
        
        return [
            AnalysisType(
                id=analysis.id,
                stock_id=analysis.stock_id,
                user_id=analysis.user_id,
                analysis_type=AnalysisTypeEnum(analysis.analysis_type.value),
                prompt=analysis.prompt,
                result=analysis.result,
                confidence=analysis.confidence,
                status=AnalysisStatusEnum(analysis.status.value),
                provider=getattr(analysis, 'provider', None),
                model_name=getattr(analysis, 'model_name', None),
                created_at=analysis.created_at,
                completed_at=analysis.completed_at,
            )
            for analysis in analyses
        ]
    
    @strawberry.mutation
    async def create_analysis(
        self,
        input: CreateAnalysisInput,
        info: Info = None,
    ) -> AnalysisType:
        """Create a new analysis"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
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
        
        # Default provider: Anthropic (system key fallback)
        provider = LLMProvider.ANTHROPIC
        
        # Rate limit check
        try:
            await LLMRateLimiter.check_rate_limit(user_id, provider, increment=False)
        except Exception as e:
            raise ValueError(f"Rate limit exceeded: {str(e)}")
        
        analysis = await use_case.create_analysis(
            stock_id=input.stock_id,
            user_id=user_id,
            analysis_type=input.analysis_type,
            custom_prompt=input.prompt,
            provider=provider,
            model_name=None,
        )
        
        return AnalysisType(
            id=analysis.id,
            stock_id=analysis.stock_id,
            user_id=analysis.user_id,
            analysis_type=AnalysisTypeEnum(analysis.analysis_type.value),
            prompt=analysis.prompt,
            result=analysis.result,
            confidence=analysis.confidence,
            status=AnalysisStatusEnum(analysis.status.value),
            provider=getattr(analysis, 'provider', None),
            model_name=getattr(analysis, 'model_name', None),
            created_at=analysis.created_at,
            completed_at=analysis.completed_at,
        )
    
    @strawberry.mutation
    async def create_analysis_with_provider(
        self,
        input: CreateAnalysisWithProviderInput,
        info: Info = None,
    ) -> AnalysisType:
        """Create analysis with specific provider"""
        current_user = await authenticate_graphql_request(info)
        if not current_user:
            raise ValueError("Authentication required")
        
        db = info.context["db"]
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
        
        # Determine provider (Anthropic is the default)
        provider = LLMProvider(input.provider) if input.provider else LLMProvider.ANTHROPIC
        
        # Rate limit check
        try:
            await LLMRateLimiter.check_rate_limit(user_id, provider, increment=False)
        except Exception as e:
            raise ValueError(f"Rate limit exceeded: {str(e)}")
        
        analysis = await use_case.create_analysis(
            stock_id=input.stock_id,
            user_id=user_id,
            analysis_type=input.analysis_type,
            custom_prompt=input.prompt,
            provider=provider,
            model_name=input.model_name,
        )
        
        return AnalysisType(
            id=analysis.id,
            stock_id=analysis.stock_id,
            user_id=analysis.user_id,
            analysis_type=AnalysisTypeEnum(analysis.analysis_type.value),
            prompt=analysis.prompt,
            result=analysis.result,
            confidence=analysis.confidence,
            status=AnalysisStatusEnum(analysis.status.value),
            provider=getattr(analysis, 'provider', None),
            model_name=getattr(analysis, 'model_name', None),
            created_at=analysis.created_at,
            completed_at=analysis.completed_at,
        )
    
    @strawberry.subscription
    async def subscribe_analysis_updates(
        self,
        analysis_id: int,
        info: Info = None,
    ) -> AsyncIterator[AnalysisType]:
        """Subscribe to analysis status updates"""
        # This will be implemented with WebSocket/SSE
        # For now, return a placeholder
        yield None

