"""Celery tasks - User-focused automations with multi-provider support"""
from datetime import datetime, timedelta
from src.infrastructure.scheduler.celery_app import celery_app
from src.infrastructure.messaging.kafka_producer import kafka_producer
from src.infrastructure.database.base import AsyncSessionLocal
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import RecommendationRepository
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.domain.entities.schedule import ScheduleStatus, ScheduleFrequency
from src.domain.entities.analysis import AnalysisType
from src.domain.entities.user_api_key import LLMProvider
import logging
import asyncio

logger = logging.getLogger(__name__)


def run_async(coro):
    """
    Run async coroutine in Celery task context.
    Creates a new event loop for each task to avoid conflicts.
    """
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(coro)
        finally:
            loop.close()
    except Exception as e:
        logger.error(f"Async execution error: {e}")
        raise


# ============================================================================
# USER-FOCUSED AUTOMATION: Auto-analyze when user views stock
# ============================================================================

@celery_app.task(name="auto_analyze_stock", bind=True, max_retries=2)
def auto_analyze_stock(self, stock_id: int, user_id: int, symbol: str):
    """
    Automatically create an analysis when user views a stock for the first time.
    Uses all available LLM providers for comprehensive analysis.
    """
    logger.info(f"Auto-analyzing stock {symbol} (ID: {stock_id}) for user {user_id}")
    
    async def _auto_analyze():
        async with AsyncSessionLocal() as session:
            analysis_repo = AnalysisRepository(session)
            stock_repo = StockRepository(session)
            api_key_repo = UserAPIKeyRepository(session)
            
            # Check if user already has an analysis for this stock
            user_analyses = await analysis_repo.get_by_user_id(user_id, limit=100, offset=0)
            existing = [a for a in user_analyses if a.stock_id == stock_id]
            
            if existing:
                logger.info(f"User {user_id} already has {len(existing)} analyses for stock {stock_id}")
                return {"status": "skipped", "reason": "existing_analysis"}
            
            # Get stock data
            stock = await stock_repo.get_by_id(stock_id)
            if not stock:
                return {"status": "error", "reason": "stock_not_found"}
            
            # Find all available providers for this user
            available_providers = []
            
            # Check for API keys
            for p in [LLMProvider.GEMINI, LLMProvider.OPENAI, LLMProvider.ANTHROPIC]:
                key = await api_key_repo.get_by_user_and_provider(user_id, p)
                if key:
                    available_providers.append((p, key.api_key))
            
            # Always include local (Ollama) as fallback
            available_providers.append((LLMProvider.LOCAL, None))
            
            # Create analyses for all available providers
            from src.domain.entities.analysis import Analysis, AnalysisStatus
            
            created_analyses = []
            for provider, api_key in available_providers[:3]:  # Max 3 providers
                analysis = Analysis(
                    id=None,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_type=AnalysisType.SENTIMENT,
                    status=AnalysisStatus.PENDING,
                    result=None,
                    confidence=None,
                    prompt=f"Analyze {symbol} using {provider.value}",
                    created_at=datetime.utcnow(),
                )
                
                created = await analysis_repo.create(analysis)
                created_analyses.append((created, provider, api_key))
            
            # Queue processing for each provider
            for analysis, provider, api_key in created_analyses:
                process_analysis_with_provider.delay(
                    analysis_id=analysis.id,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_type="sentiment",
                    provider=provider.value,
                    api_key=api_key,
                    prompt=f"Quick sentiment analysis for {symbol}"
                )
            
            logger.info(f"Created {len(created_analyses)} analyses for user {user_id}, stock {symbol}")
            
            return {
                "status": "success",
                "analyses_created": len(created_analyses),
                "providers": [p.value for p, _ in available_providers[:3]],
                "created_at": datetime.utcnow().isoformat()
            }
    
    try:
        return run_async(_auto_analyze())
    except Exception as e:
        logger.error(f"Error in auto-analyze: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# MULTI-PROVIDER ANALYSIS: Process with specific LLM provider
# ============================================================================

@celery_app.task(name="process_analysis_with_provider", bind=True, max_retries=2)
def process_analysis_with_provider(
    self, 
    analysis_id: int, 
    stock_id: int, 
    user_id: int, 
    analysis_type: str,
    provider: str,
    api_key: str = None,
    prompt: str = None
):
    """Process analysis with a specific LLM provider"""
    logger.info(f"Processing analysis {analysis_id} with provider {provider}")
    
    async def _process():
        async with AsyncSessionLocal() as session:
            from src.infrastructure.external.llm_factory import LLMFactory
            from src.domain.entities.analysis import AnalysisStatus
            
            analysis_repo = AnalysisRepository(session)
            stock_repo = StockRepository(session)
            
            # Get analysis
            analysis = await analysis_repo.get_by_id(analysis_id)
            if not analysis:
                raise ValueError(f"Analysis {analysis_id} not found")
            
            # Update status
            analysis.mark_in_progress()
            await analysis_repo.update(analysis)
            
            # Get stock
            stock = await stock_repo.get_by_id(stock_id)
            if not stock:
                raise ValueError(f"Stock {stock_id} not found")
            
            # Get price data
            price_data = await stock_repo.get_latest_price(stock_id)
            stock_data = {
                "symbol": stock.symbol,
                "name": stock.name,
                "price": float(price_data.price) if price_data else 0,
                "volume": price_data.volume if price_data else 0,
            }
            
            # Analyze with specified provider
            provider_enum = LLMProvider(provider)
            
            result = await LLMFactory.analyze_with_provider(
                provider=provider_enum,
                symbol=stock.symbol,
                stock_data=stock_data,
                analysis_type=analysis_type,
                api_key=api_key,
                prompt=prompt or analysis.prompt,
            )
            
            # Complete the analysis
            from decimal import Decimal
            confidence = Decimal("0.75")
            
            if result:
                result["provider"] = provider
                analysis.complete(result, confidence)
            else:
                analysis.fail("No result from LLM")
            
            await analysis_repo.update(analysis)
            
            # Generate recommendation if successful
            if analysis.status == AnalysisStatus.COMPLETED:
                generate_recommendation.delay(
                    analysis_id=analysis_id,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_result=result
                )
                
                kafka_producer.publish_analysis_completed(
                    analysis_id=analysis_id,
                    stock_id=stock_id,
                    user_id=user_id,
                    result=result,
                )
            
            return {
                "status": "success",
                "analysis_id": analysis_id,
                "provider": provider,
                "completed_at": datetime.utcnow().isoformat()
            }
    
    try:
        return run_async(_process())
    except Exception as e:
        logger.error(f"Error processing analysis {analysis_id} with {provider}: {e}")
        
        # Mark analysis as failed
        async def _mark_failed():
            async with AsyncSessionLocal() as session:
                analysis_repo = AnalysisRepository(session)
                analysis = await analysis_repo.get_by_id(analysis_id)
                if analysis:
                    analysis.fail(str(e))
                    await analysis_repo.update(analysis)
        
        try:
            run_async(_mark_failed())
        except:
            pass
        
        return {"status": "error", "error": str(e), "provider": provider}


# ============================================================================
# USER-FOCUSED AUTOMATION: User onboarding
# ============================================================================

@celery_app.task(name="user_onboarding")
def user_onboarding(user_id: int):
    """Run when a new user registers"""
    logger.info(f"Running onboarding for user {user_id}")
    
    async def _onboard():
        async with AsyncSessionLocal() as session:
            analysis_repo = AnalysisRepository(session)
            user_analyses = await analysis_repo.get_by_user_id(user_id, limit=1, offset=0)
            
            if user_analyses:
                return {"status": "skipped", "reason": "user_has_data"}
            
            logger.info(f"User {user_id} onboarding complete")
            return {
                "status": "success",
                "message": "Onboarding complete, auto-analysis will trigger on first stock view",
                "onboarded_at": datetime.utcnow().isoformat()
            }
    
    try:
        return run_async(_onboard())
    except Exception as e:
        logger.error(f"Error in user onboarding: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# USER-FOCUSED AUTOMATION: Generate recommendation
# ============================================================================

@celery_app.task(name="generate_recommendation")
def generate_recommendation(analysis_id: int, stock_id: int, user_id: int, analysis_result: dict):
    """Generate recommendation after analysis completes"""
    logger.info(f"Generating recommendation for analysis {analysis_id}")
    
    async def _generate():
        async with AsyncSessionLocal() as session:
            from src.domain.entities.recommendation import Recommendation, RecommendationType
            from decimal import Decimal
            
            recommendation_repo = RecommendationRepository(session)
            
            rec_type = RecommendationType.HOLD
            score = Decimal("5.0")
            confidence = Decimal("0.70")
            reasoning = "Based on analysis results"
            
            if analysis_result:
                result_str = str(analysis_result).lower()
                provider = analysis_result.get("provider", "unknown")
                
                if any(word in result_str for word in ["bullish", "positive", "buy", "strong", "growth", "upward"]):
                    rec_type = RecommendationType.BUY
                    score = Decimal("7.5")
                    confidence = Decimal("0.75")
                    reasoning = f"Positive sentiment detected by {provider}. Consider buying."
                elif any(word in result_str for word in ["bearish", "negative", "sell", "decline", "downward", "risk"]):
                    rec_type = RecommendationType.SELL
                    score = Decimal("3.0")
                    confidence = Decimal("0.72")
                    reasoning = f"Negative sentiment detected by {provider}. Consider reducing position."
                else:
                    reasoning = f"Mixed signals from {provider}. Hold current position."
            
            recommendation = Recommendation(
                id=None,
                stock_id=stock_id,
                user_id=user_id,
                recommendation_type=rec_type,
                score=score,
                reasoning=reasoning,
                confidence=confidence,
                created_at=datetime.utcnow(),
            )
            
            created = await recommendation_repo.create(recommendation)
            logger.info(f"Created recommendation {created.id}: {rec_type.value}")
            
            return {
                "status": "success",
                "recommendation_id": created.id,
                "type": rec_type.value,
            }
    
    try:
        return run_async(_generate())
    except Exception as e:
        logger.error(f"Error generating recommendation: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# SCHEDULED TASKS
# ============================================================================

@celery_app.task(name="execute_scheduled_analysis")
def execute_scheduled_analysis(schedule_id: int, stock_id: int, user_id: int, analysis_type: str):
    """Execute scheduled analysis"""
    logger.info(f"Executing scheduled analysis {schedule_id}")
    
    async def _execute():
        async with AsyncSessionLocal() as session:
            from src.domain.entities.analysis import Analysis, AnalysisStatus, AnalysisType as AT
            
            analysis_repo = AnalysisRepository(session)
            schedule_repo = ScheduleRepository(session)
            api_key_repo = UserAPIKeyRepository(session)
            
            schedule = await schedule_repo.get_by_id(schedule_id)
            if not schedule:
                raise ValueError(f"Schedule {schedule_id} not found")
            
            # Find available providers
            available_providers = []
            for p in [LLMProvider.GEMINI, LLMProvider.OPENAI, LLMProvider.ANTHROPIC]:
                key = await api_key_repo.get_by_user_and_provider(user_id, p)
                if key:
                    available_providers.append((p, key.api_key))
            available_providers.append((LLMProvider.LOCAL, None))
            
            # Create analysis for primary provider
            provider, api_key = available_providers[0]
            
            analysis = Analysis(
                id=None,
                stock_id=stock_id,
                user_id=user_id,
                analysis_type=AT(analysis_type),
                status=AnalysisStatus.PENDING,
                result=None,
                confidence=None,
                prompt=f"Scheduled {analysis_type} analysis",
                created_at=datetime.utcnow(),
            )
            
            created = await analysis_repo.create(analysis)
            
            # Update schedule
            schedule.last_run = datetime.utcnow()
            await schedule_repo.update(schedule)
            
            # Queue processing
            process_analysis_with_provider.delay(
                analysis_id=created.id,
                stock_id=stock_id,
                user_id=user_id,
                analysis_type=analysis_type,
                provider=provider.value,
                api_key=api_key,
            )
            
            return {
                "status": "success",
                "schedule_id": schedule_id,
                "analysis_id": created.id,
                "provider": provider.value,
            }
    
    try:
        return run_async(_execute())
    except Exception as e:
        logger.error(f"Error executing scheduled analysis: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="check_and_execute_schedules")
def check_and_execute_schedules():
    """Periodically check and execute due schedules"""
    logger.info("Checking scheduled analyses...")
    
    async def _check():
        async with AsyncSessionLocal() as session:
            schedule_repo = ScheduleRepository(session)
            schedules = await schedule_repo.get_all_active()
            
            now = datetime.utcnow()
            executed = 0
            
            for schedule in schedules:
                should_run = False
                last_run = schedule.last_run
                
                if last_run and last_run.tzinfo:
                    last_run = last_run.replace(tzinfo=None)
                
                if schedule.frequency == ScheduleFrequency.HOURLY:
                    should_run = not last_run or (now - last_run) >= timedelta(hours=1)
                elif schedule.frequency == ScheduleFrequency.DAILY:
                    should_run = not last_run or (now - last_run) >= timedelta(days=1)
                elif schedule.frequency == ScheduleFrequency.WEEKLY:
                    should_run = not last_run or (now - last_run) >= timedelta(weeks=1)
                
                if should_run:
                    execute_scheduled_analysis.delay(
                        schedule_id=schedule.id,
                        stock_id=schedule.stock_id,
                        user_id=schedule.user_id,
                        analysis_type=schedule.analysis_type.value,
                    )
                    executed += 1
            
            return {"checked": len(schedules), "executed": executed}
    
    try:
        return run_async(_check())
    except Exception as e:
        logger.error(f"Error checking schedules: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="fetch_stock_prices")
def fetch_stock_prices(symbol: str):
    """Fetch stock prices"""
    logger.info(f"Fetching prices for {symbol}")
    
    async def _fetch():
        from src.infrastructure.external.yahoo_finance import YahooFinanceClient
        from src.domain.value_objects.symbol import Symbol
        
        yahoo_client = YahooFinanceClient()
        price_data = await yahoo_client.get_current_price(symbol)
        
        if not price_data:
            return None
        
        async with AsyncSessionLocal() as session:
            stock_repo = StockRepository(session)
            symbol_obj = Symbol(symbol)
            stock = await stock_repo.get_by_symbol(symbol_obj)
            
            if stock and stock.id:
                price_entity = yahoo_client.to_stock_price_entity(stock.id, price_data)
                await stock_repo.add_price(price_entity)
                kafka_producer.publish_stock_update(symbol, price_data)
        
        return price_data
    
    try:
        result = run_async(_fetch())
        return {"status": "success", "symbol": symbol, "price": result.get("price") if result else None}
    except Exception as e:
        logger.error(f"Error fetching prices for {symbol}: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="fetch_watched_stock_prices")
def fetch_watched_stock_prices():
    """Fetch prices for all watched stocks"""
    logger.info("Fetching prices for watched stocks...")
    
    async def _fetch_all():
        async with AsyncSessionLocal() as session:
            stock_repo = StockRepository(session)
            watched = await stock_repo.get_all_watched()
            
            fetched = 0
            for stock in watched[:10]:  # Limit to avoid rate limits
                fetch_stock_prices.delay(stock.symbol)
                fetched += 1
                await asyncio.sleep(0.5)  # Rate limit
            
            return {"fetched": fetched}
    
    try:
        return run_async(_fetch_all())
    except Exception as e:
        logger.error(f"Error fetching watched stocks: {e}")
        return {"status": "error", "error": str(e)}


# Legacy task for backward compatibility
@celery_app.task(name="process_analysis")
def process_analysis(analysis_id: int, stock_id: int, user_id: int, analysis_type: str, prompt: str = None):
    """Process analysis - routes to multi-provider task"""
    return process_analysis_with_provider.delay(
        analysis_id=analysis_id,
        stock_id=stock_id,
        user_id=user_id,
        analysis_type=analysis_type,
        provider="local",
        api_key=None,
        prompt=prompt,
    )
