"""Analyze stock use case"""
from typing import Dict, Any, Optional
from decimal import Decimal
import logging
from src.domain.entities.analysis import Analysis, AnalysisType, AnalysisStatus
from src.domain.entities.user_api_key import LLMProvider
from src.domain.repositories.analysis_repository import IAnalysisRepository
from src.domain.repositories.stock_repository import IStockRepository
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.services.stock_analysis_service import StockAnalysisService
from src.infrastructure.external.llm_factory import LLMFactory
from src.infrastructure.services.llm_rate_limiter import LLMRateLimiter

logger = logging.getLogger(__name__)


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
                # Use model from API key if model_name not provided
                if not model_name and user_key.model_name:
                    model_name = user_key.model_name
            else:
                # No API key found for requested provider - fallback to best available
                logger.warning(f"No API key found for provider {provider}. Finding fallback provider...")
                # Try to find best available provider
                provider_priority = [
                    LLMProvider.GEMINI,
                    LLMProvider.OPENAI,
                    LLMProvider.ANTHROPIC,
                    LLMProvider.LOCAL,
                ]
                
                fallback_provider = None
                for preferred_provider in provider_priority:
                    if preferred_provider == LLMProvider.LOCAL:
                        fallback_provider = LLMProvider.LOCAL
                        break
                    else:
                        fallback_key = await self._api_key_repository.get_by_user_and_provider(
                            user_id=analysis.user_id,
                            provider=preferred_provider,
                        )
                        if fallback_key:
                            fallback_provider = preferred_provider
                            api_key = fallback_key.api_key
                            if not model_name and fallback_key.model_name:
                                model_name = fallback_key.model_name
                            break
                
                if fallback_provider:
                    provider = fallback_provider
                    logger.info(f"Using fallback provider: {provider}")
                else:
                    # Last resort: use LOCAL
                    provider = LLMProvider.LOCAL
                    logger.info(f"No API keys found, using LOCAL provider")
        
        # Mark as in progress
        analysis.mark_in_progress()
        await self._analysis_repository.update(analysis)
        
        try:
            # Get stock price data
            price_data = await self._stock_repository.get_latest_price(analysis.stock_id)
            stock_data = {
                "symbol": stock.symbol,
                "name": stock.name,
                "price": float(price_data.price) if price_data else 0,
                "volume": price_data.volume if price_data else 0,
                "sector": stock.sector,
                "industry": stock.industry,
            }
            
            # Get user risk profile to personalize analysis
            risk_profile_context = await self._get_user_risk_profile_context(analysis.user_id)
            if risk_profile_context:
                stock_data["user_context"] = risk_profile_context

            # Get sentiment data
            sentiment_context = None

            # Get financials data
            financials_context = None
            try:
                from src.application.use_cases.get_financials_use_case import GetFinancialsUseCase
                from src.infrastructure.external.sec_financials_client import SECFinancialsClient
                from src.infrastructure.cache.redis_cache import cache

                financials_use_case = GetFinancialsUseCase(cache=cache, client=SECFinancialsClient())
                financials_result = await financials_use_case.execute(stock.symbol)
                if financials_result:
                    financials_context = financials_result.to_dict()
            except Exception as e:
                logger.warning("Could not fetch financials for %s: %s", stock.symbol, e)
                financials_context = None

            # Enhance prompt with risk profile, sentiment, and fundamentals if available
            enhanced_prompt = analysis.prompt
            if risk_profile_context or sentiment_context or financials_context:
                enhanced_prompt = self._enhance_prompt_with_profile(
                    analysis.prompt,
                    risk_profile_context or {},
                    stock,
                    sentiment_data=sentiment_context,
                    financials_data=financials_context,
                )
            
            # Analyze with LLM
            result = await LLMFactory.analyze_with_provider(
                provider=provider,
                symbol=stock.symbol,
                stock_data=stock_data,
                analysis_type=analysis.analysis_type.value,
                api_key=api_key,
                model_name=model_name,
                prompt=enhanced_prompt,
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
    
    async def _get_user_risk_profile_context(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user risk profile context for personalized analysis"""
        try:
            from src.infrastructure.database.repositories.risk_profile_repository import RiskProfileRepository
            from src.infrastructure.database.base import AsyncSessionLocal
            
            async with AsyncSessionLocal() as session:
                risk_repo = RiskProfileRepository(session)
                profile = await risk_repo.get_by_user_id(user_id)
                
                if not profile:
                    return None
                
                context = {
                    "risk_tolerance": profile.risk_tolerance.value if profile.risk_tolerance else None,
                    "investment_horizon": profile.investment_horizon.value if profile.investment_horizon else None,
                    "income_level": profile.income_level.value if profile.income_level else None,
                    "preferred_sectors": profile.preferred_sectors,
                    "esg_preference": profile.esg_preference,
                    "dividend_preference": profile.dividend_preference,
                    "max_loss_tolerance": float(profile.max_loss_tolerance) if profile.max_loss_tolerance else None,
                }
                
                # Remove None values
                return {k: v for k, v in context.items() if v is not None}
        except Exception as e:
            # Log but don't fail analysis if profile fetch fails
            import logging
            logger = logging.getLogger(__name__)
            logger.debug(f"Could not fetch risk profile for user {user_id}: {e}")
            return None
    
    def _enhance_prompt_with_profile(
        self,
        base_prompt: str,
        risk_profile: Dict[str, Any],
        stock: Any,
        sentiment_data: Optional[Dict[str, Any]] = None,
        financials_data: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Enhance prompt with user risk profile information"""
        profile_parts = []

        if risk_profile.get("risk_tolerance"):
            profile_parts.append(f"User's risk tolerance: {risk_profile['risk_tolerance']}")

        if risk_profile.get("investment_horizon"):
            profile_parts.append(f"Investment horizon: {risk_profile['investment_horizon']}")

        if risk_profile.get("preferred_sectors"):
            sectors = risk_profile['preferred_sectors']
            if sectors:
                profile_parts.append(f"User prefers these sectors: {sectors}")
                # Check if stock matches preferred sectors
                if stock.sector and stock.sector in sectors:
                    profile_parts.append(f"NOTE: This stock ({stock.symbol}) is in user's preferred sector ({stock.sector})")

        if risk_profile.get("esg_preference"):
            profile_parts.append("User has ESG (Environmental, Social, Governance) preferences - consider ESG factors in analysis")

        if risk_profile.get("dividend_preference"):
            profile_parts.append("User prefers dividend-paying stocks - emphasize dividend analysis if applicable")

        if risk_profile.get("max_loss_tolerance"):
            profile_parts.append(f"User's maximum acceptable loss: {risk_profile['max_loss_tolerance']:.2f}% - ensure risk assessment respects this limit")

        if not profile_parts:
            result = base_prompt
        else:
            profile_context = "\n".join(profile_parts)
            result = f"""{base_prompt}

USER PROFILE CONTEXT (IMPORTANT - personalize analysis based on this):
{profile_context}

Please tailor your analysis and recommendations to match the user's risk profile and preferences.
"""

        fundamentals_parts = []
        if financials_data:
            stmts = financials_data.get("statements", [])
            if stmts:
                latest = stmts[0]
                rev = latest.get("revenue")
                ni = latest.get("net_income")
                fcf = latest.get("free_cash_flow")
                year = latest.get("year")
                fundamentals_parts.append(f"Latest annual financials ({year}):")
                if rev:
                    fundamentals_parts.append(f"  Revenue: ${rev/1e9:.1f}B")
                if ni:
                    fundamentals_parts.append(f"  Net Income: ${ni/1e9:.1f}B")
                if fcf:
                    fundamentals_parts.append(f"  Free Cash Flow: ${fcf/1e9:.1f}B")
            dcf = financials_data.get("dcf")
            if dcf:
                fundamentals_parts.append(
                    f"DCF Valuation: enterprise value ~${dcf.get('intrinsic_value', 0)/1e9:.1f}B "
                    f"(vs market cap: {dcf.get('upside_pct', 0):+.1f}%)"
                )

        if fundamentals_parts:
            result += "\n\nFUNDAMENTAL DATA (use in your analysis):\n"
            result += "\n".join(fundamentals_parts)

        return result
    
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

