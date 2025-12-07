"""Analyze stock use case"""
from typing import Dict, Any, Optional
from decimal import Decimal
from src.domain.entities.analysis import Analysis, AnalysisType, AnalysisStatus
from src.domain.entities.user_api_key import LLMProvider
from src.domain.repositories.analysis_repository import IAnalysisRepository
from src.domain.repositories.stock_repository import IStockRepository
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.services.stock_analysis_service import StockAnalysisService
from src.infrastructure.external.llm_factory import LLMFactory
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter


class AnalyzeStockUseCase:
    """Use case for analyzing stocks"""
    
    def __init__(
        self,
        analysis_repository: IAnalysisRepository,
        stock_repository: IStockRepository,
        analysis_service: StockAnalysisService,
        api_key_repository: Optional[UserAPIKeyRepository] = None,
    ):
        self._analysis_repository = analysis_repository
        self._stock_repository = stock_repository
        self._analysis_service = analysis_service
        self._api_key_repository = api_key_repository
    
    async def create_analysis(
        self,
        stock_id: int,
        user_id: int,
        analysis_type: str,
        custom_prompt: Optional[str] = None,
        provider: Optional[LLMProvider] = None,
        model_name: Optional[str] = None,
    ) -> Analysis:
        """Create a new analysis"""
        # Validate stock exists
        stock = await self._stock_repository.get_by_id(stock_id)
        if not stock:
            raise ValueError(f"Stock with id {stock_id} not found")
        
        # Check rate limit if provider is specified
        if provider:
            await LLMRateLimiter.check_rate_limit(user_id, provider)
        
        # Create analysis entity
        analysis_type_enum = AnalysisType(analysis_type)
        
        # Default prompt if not provided
        prompt = custom_prompt or self._get_default_prompt(analysis_type_enum)
        
        analysis = Analysis(
            id=None,
            stock_id=stock_id,
            user_id=user_id,
            analysis_type=analysis_type_enum,
            prompt=prompt,
            status=AnalysisStatus.PENDING,
        )
        
        # Save to repository
        created_analysis = await self._analysis_repository.create(analysis)
        
        # Start analysis process if provider is specified
        if provider:
            await self._process_analysis_with_provider(
                analysis=created_analysis,
                provider=provider,
                model_name=model_name,
            )
        
        return created_analysis
    
    async def _process_analysis_with_provider(
        self,
        analysis: Analysis,
        provider: LLMProvider,
        model_name: Optional[str] = None,
    ):
        """Process analysis with specified provider"""
        # Get stock data
        stock = await self._stock_repository.get_by_id(analysis.stock_id)
        if not stock:
            return
        
        # Get user API key if needed
        api_key = None
        if provider != LLMProvider.LOCAL and self._api_key_repository:
            user_key = await self._api_key_repository.get_by_user_and_provider(
                user_id=analysis.user_id,
                provider=provider,
            )
            if user_key:
                api_key = user_key.api_key
        
        # Mark as in progress
        analysis.mark_in_progress()
        await self._analysis_repository.update(analysis)
        
        try:
            # Get stock price data
            price_data = await self._stock_repository.get_latest_price(analysis.stock_id)
            stock_data = {
                "symbol": stock.symbol,
                "price": float(price_data.price) if price_data else 0,
                "volume": price_data.volume if price_data else 0,
            }
            
            # Analyze with LLM
            result = await LLMFactory.analyze_with_provider(
                provider=provider,
                symbol=stock.symbol,
                stock_data=stock_data,
                analysis_type=analysis.analysis_type.value,
                api_key=api_key,
                model_name=model_name,
                prompt=analysis.prompt,
            )
            
            # Calculate confidence
            confidence = self._analysis_service.calculate_confidence(
                result,
                analysis.analysis_type,
            )
            
            # Complete analysis
            completed_analysis = await self.complete_analysis(analysis.id, result)
            
            # Generate recommendation
            from src.infrastructure.services.recommendation_engine import RecommendationEngine
            from src.domain.services.recommendation_service import RecommendationService
            
            recommendation_service = RecommendationService()
            engine = RecommendationEngine(
                recommendation_repository=None,  # Will be injected
                stock_repository=self._stock_repository,
                recommendation_service=recommendation_service,
            )
            
            # We need recommendation repository - this will be handled by Kafka event
            # For now, just complete the analysis
            
            return completed_analysis
        except Exception as e:
            # Mark as failed
            await self.fail_analysis(analysis.id)
            raise
    
    async def complete_analysis(
        self,
        analysis_id: int,
        result: Dict[str, Any],
    ) -> Analysis:
        """Complete analysis with results"""
        analysis = await self._analysis_repository.get_by_id(analysis_id)
        if not analysis:
            raise ValueError(f"Analysis with id {analysis_id} not found")
        
        # Validate result
        if not self._analysis_service.validate_analysis_result(
            result,
            analysis.analysis_type,
        ):
            raise ValueError("Invalid analysis result structure")
        
        # Calculate confidence
        confidence = self._analysis_service.calculate_confidence(
            result,
            analysis.analysis_type,
        )
        
        # Complete analysis
        analysis.complete(result, confidence)
        
        return await self._analysis_repository.update(analysis)
    
    async def fail_analysis(self, analysis_id: int) -> Analysis:
        """Mark analysis as failed"""
        analysis = await self._analysis_repository.get_by_id(analysis_id)
        if not analysis:
            raise ValueError(f"Analysis with id {analysis_id} not found")
        
        analysis.fail()
        return await self._analysis_repository.update(analysis)
    
    def _get_default_prompt(self, analysis_type: AnalysisType) -> str:
        """Get default prompt for analysis type"""
        prompts = {
            AnalysisType.TECHNICAL: (
                "Perform a technical analysis of this stock. "
                "Include price trends, support/resistance levels, "
                "and technical indicators."
            ),
            AnalysisType.FUNDAMENTAL: (
                "Perform a fundamental analysis of this stock. "
                "Include financial metrics, valuation, and company health."
            ),
            AnalysisType.SENTIMENT: (
                "Analyze market sentiment for this stock. "
                "Include news sentiment, social media trends, "
                "and overall market perception."
            ),
            AnalysisType.COMPREHENSIVE: (
                "Perform a comprehensive analysis of this stock. "
                "Include technical, fundamental, and sentiment analysis. "
                "Provide a complete investment recommendation."
            ),
        }
        return prompts.get(analysis_type, "Analyze this stock.")

