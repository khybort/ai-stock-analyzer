"""Celery tasks - User-focused automations"""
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


def get_or_create_event_loop():
    """Get or create event loop for running async functions"""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_closed():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop


# ============================================================================
# USER-FOCUSED AUTOMATION: Auto-analyze when user views stock
# ============================================================================

@celery_app.task(name="auto_analyze_stock")
def auto_analyze_stock(stock_id: int, user_id: int, symbol: str):
    """
    Automatically create an analysis when user views a stock for the first time.
    This provides instant value without requiring manual action.
    
    Triggered by: Stock detail page view (if no existing analysis)
    """
    logger.info(f"Auto-analyzing stock {symbol} (ID: {stock_id}) for user {user_id}")
    
    try:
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
                
                # Determine LLM provider
                provider = LLMProvider.LOCAL
                api_key = None
                
                for p in [LLMProvider.OPENAI, LLMProvider.ANTHROPIC, LLMProvider.GEMINI]:
                    key = await api_key_repo.get_by_user_and_provider(user_id, p)
                    if key:
                        provider = p
                        api_key = key.api_key
                        break
                
                # Create a quick sentiment analysis (fastest type)
                from src.domain.entities.analysis import Analysis, AnalysisStatus
                from src.domain.services.stock_analysis_service import StockAnalysisService
                
                analysis = Analysis(
                    id=None,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_type=AnalysisType.SENTIMENT,  # Quick analysis
                    status=AnalysisStatus.PENDING,
                    result=None,
                    confidence=None,
                    prompt="Quick sentiment analysis for stock overview",
                    created_at=datetime.utcnow(),
                )
                
                created_analysis = await analysis_repo.create(analysis)
                
                # Queue the actual processing
                process_analysis.delay(
                    analysis_id=created_analysis.id,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_type="sentiment",
                    prompt="Quick sentiment analysis for stock overview"
                )
                
                logger.info(f"Auto-created analysis {created_analysis.id} for user {user_id}, stock {symbol}")
                
                return {
                    "status": "success",
                    "analysis_id": created_analysis.id,
                    "created_at": datetime.utcnow().isoformat()
                }
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_auto_analyze())
        return result
        
    except Exception as e:
        logger.error(f"Error in auto-analyze: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# USER-FOCUSED AUTOMATION: User onboarding - First analysis
# ============================================================================

@celery_app.task(name="user_onboarding")
def user_onboarding(user_id: int):
    """
    Run when a new user registers. Sets up initial data and creates
    a sample analysis to demonstrate the system's capabilities.
    
    Triggered by: User registration
    """
    logger.info(f"Running onboarding for user {user_id}")
    
    try:
        async def _onboard():
            async with AsyncSessionLocal() as session:
                analysis_repo = AnalysisRepository(session)
                
                # Check if user already has any analyses
                user_analyses = await analysis_repo.get_by_user_id(user_id, limit=1, offset=0)
                
                if user_analyses:
                    return {"status": "skipped", "reason": "user_has_data"}
                
                # User is new - they will get auto-analysis on first stock view
                logger.info(f"User {user_id} onboarding complete - awaiting first stock view")
                
                return {
                    "status": "success",
                    "message": "Onboarding complete, auto-analysis will trigger on first stock view",
                    "onboarded_at": datetime.utcnow().isoformat()
                }
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_onboard())
        return result
        
    except Exception as e:
        logger.error(f"Error in user onboarding: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# USER-FOCUSED AUTOMATION: Generate recommendation after analysis
# ============================================================================

@celery_app.task(name="generate_recommendation")
def generate_recommendation(analysis_id: int, stock_id: int, user_id: int, analysis_result: dict):
    """
    Automatically generate a recommendation after an analysis completes.
    This provides actionable insights to the user.
    
    Triggered by: Analysis completion
    """
    logger.info(f"Generating recommendation for analysis {analysis_id}")
    
    try:
        async def _generate():
            async with AsyncSessionLocal() as session:
                from src.domain.entities.recommendation import Recommendation, RecommendationType
                from decimal import Decimal
                
                recommendation_repo = RecommendationRepository(session)
                
                # Determine recommendation type based on analysis result
                rec_type = RecommendationType.HOLD  # Default
                score = Decimal("5.0")
                confidence = Decimal("0.70")
                reasoning = "Based on analysis results"
                
                if analysis_result:
                    result_str = str(analysis_result).lower()
                    
                    # Simple sentiment detection
                    if any(word in result_str for word in ["bullish", "positive", "buy", "strong", "growth", "upward"]):
                        rec_type = RecommendationType.BUY
                        score = Decimal("7.5")
                        confidence = Decimal("0.75")
                        reasoning = "Positive sentiment detected in analysis. Consider buying."
                    elif any(word in result_str for word in ["bearish", "negative", "sell", "decline", "downward", "risk"]):
                        rec_type = RecommendationType.SELL
                        score = Decimal("3.0")
                        confidence = Decimal("0.72")
                        reasoning = "Negative sentiment detected. Consider reducing position."
                    else:
                        reasoning = "Mixed signals in analysis. Hold current position."
                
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
                    "created_at": datetime.utcnow().isoformat()
                }
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_generate())
        return result
        
    except Exception as e:
        logger.error(f"Error generating recommendation: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# EXISTING TASKS (Updated)
# ============================================================================

@celery_app.task(name="execute_scheduled_analysis")
def execute_scheduled_analysis(schedule_id: int, stock_id: int, user_id: int, analysis_type: str):
    """Execute scheduled analysis"""
    logger.info(f"Executing scheduled analysis {schedule_id} for stock {stock_id}")
    
    try:
        async def _execute():
            async with AsyncSessionLocal() as session:
                from src.domain.entities.analysis import Analysis, AnalysisStatus, AnalysisType as AT
                
                analysis_repo = AnalysisRepository(session)
                schedule_repo = ScheduleRepository(session)
                
                # Create analysis
                analysis = Analysis(
                    id=None,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_type=AT(analysis_type) if hasattr(AT, analysis_type.upper()) else AT.COMPREHENSIVE,
                    status=AnalysisStatus.PENDING,
                    result=None,
                    confidence=None,
                    prompt=f"Scheduled {analysis_type} analysis",
                    created_at=datetime.utcnow(),
                )
                
                created = await analysis_repo.create(analysis)
                
                # Update schedule last_run
                schedule = await schedule_repo.get_by_id(schedule_id)
                if schedule:
                    schedule.last_run = datetime.utcnow()
                    await schedule_repo.update(schedule)
                
                # Queue processing
                process_analysis.delay(
                    analysis_id=created.id,
                    stock_id=stock_id,
                    user_id=user_id,
                    analysis_type=analysis_type,
                    prompt=f"Scheduled {analysis_type} analysis"
                )
                
                kafka_producer.publish_schedule_trigger(schedule_id, stock_id)
                
                return {
                    "status": "success",
                    "schedule_id": schedule_id,
                    "analysis_id": created.id,
                    "executed_at": datetime.utcnow().isoformat(),
                }
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_execute())
        return result
        
    except Exception as e:
        logger.error(f"Error executing scheduled analysis {schedule_id}: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="fetch_stock_prices")
def fetch_stock_prices(symbol: str):
    """Fetch stock prices - with rate limit awareness"""
    logger.info(f"Fetching stock prices for {symbol}")
    
    try:
        async def _fetch():
            from src.infrastructure.external.yahoo_finance import YahooFinanceClient
            from src.domain.value_objects.symbol import Symbol
            
            yahoo_client = YahooFinanceClient()
            price_data = await yahoo_client.get_current_price(symbol)
            
            if not price_data:
                logger.warning(f"No price data available for {symbol}")
                return None
            
            async with AsyncSessionLocal() as session:
                stock_repo = StockRepository(session)
                
                symbol_obj = Symbol(symbol)
                stock = await stock_repo.get_by_symbol(symbol_obj)
                
                if not stock:
                    info = await yahoo_client.get_stock_info(symbol)
                    if info:
                        stock = yahoo_client.to_stock_entity(symbol, info)
                        stock = await stock_repo.create(stock)
                
                if stock and stock.id:
                    price_entity = yahoo_client.to_stock_price_entity(stock.id, price_data)
                    await stock_repo.add_price(price_entity)
                    
                    kafka_producer.publish_stock_update(symbol, price_data)
                    
                    return price_data
            
            return None
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_fetch())
        
        return {
            "status": "success",
            "symbol": symbol,
            "fetched_at": datetime.utcnow().isoformat(),
            "price": result.get("price") if result else None,
        }
    except Exception as e:
        logger.error(f"Error fetching stock prices for {symbol}: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="process_analysis")
def process_analysis(analysis_id: int, stock_id: int, user_id: int, analysis_type: str, prompt: str = None):
    """Process analysis with LLM and auto-generate recommendation"""
    logger.info(f"Processing analysis {analysis_id}")
    
    try:
        async def _process():
            async with AsyncSessionLocal() as session:
                from src.domain.services.stock_analysis_service import StockAnalysisService
                from src.infrastructure.external.llm_factory import LLMFactory
                from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase
                
                analysis_repo = AnalysisRepository(session)
                stock_repo = StockRepository(session)
                api_key_repo = UserAPIKeyRepository(session)
                analysis_service = StockAnalysisService(analysis_repo)
                
                # Get analysis
                analysis = await analysis_repo.get_by_id(analysis_id)
                if not analysis:
                    raise ValueError(f"Analysis {analysis_id} not found")
                
                # Update status to in_progress
                analysis.mark_in_progress()
                await analysis_repo.update(analysis)
                
                # Get stock
                stock = await stock_repo.get_by_id(stock_id)
                if not stock:
                    raise ValueError(f"Stock {stock_id} not found")
                
                # Get user API key (prefer user's key, fallback to local)
                provider = LLMProvider.LOCAL
                api_key = None
                
                for p in [LLMProvider.OPENAI, LLMProvider.ANTHROPIC, LLMProvider.GEMINI]:
                    key = await api_key_repo.get_by_user_and_provider(user_id, p)
                    if key:
                        provider = p
                        api_key = key.api_key
                        break
                
                # Get stock price data
                price_data = await stock_repo.get_latest_price(stock_id)
                stock_data = {
                    "symbol": stock.symbol,
                    "name": stock.name,
                    "price": float(price_data.price) if price_data else 0,
                    "volume": price_data.volume if price_data else 0,
                }
                
                # Analyze with LLM
                result = await LLMFactory.analyze_with_provider(
                    provider=provider,
                    symbol=stock.symbol,
                    stock_data=stock_data,
                    analysis_type=analysis_type,
                    api_key=api_key,
                    prompt=prompt or analysis.prompt,
                )
                
                # Complete analysis
                use_case = AnalyzeStockUseCase(
                    analysis_repository=analysis_repo,
                    stock_repository=stock_repo,
                    analysis_service=analysis_service,
                    api_key_repository=api_key_repo,
                )
                
                completed = await use_case.complete_analysis(analysis_id, result)
                
                # Publish completion event
                kafka_producer.publish_analysis_completed(
                    analysis_id=analysis_id,
                    stock_id=stock_id,
                    user_id=user_id,
                    result=result,
                )
                
                return completed, result
        
        loop = get_or_create_event_loop()
        completed, result = loop.run_until_complete(_process())
        
        # Auto-generate recommendation after successful analysis
        if completed and result:
            generate_recommendation.delay(
                analysis_id=analysis_id,
                stock_id=stock_id,
                user_id=user_id,
                analysis_result=result
            )
        
        return {
            "status": "success",
            "analysis_id": analysis_id,
            "processed_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error processing analysis {analysis_id}: {e}")
        
        # Mark analysis as failed
        try:
            async def _mark_failed():
                async with AsyncSessionLocal() as session:
                    analysis_repo = AnalysisRepository(session)
                    analysis = await analysis_repo.get_by_id(analysis_id)
                    if analysis:
                        analysis.fail()
                        await analysis_repo.update(analysis)
            
            loop = get_or_create_event_loop()
            loop.run_until_complete(_mark_failed())
        except:
            pass
        
        return {"status": "error", "error": str(e)}


@celery_app.task(name="check_and_execute_schedules")
def check_and_execute_schedules():
    """Check for scheduled analyses and execute them"""
    logger.info("Checking for scheduled analyses to execute")
    
    try:
        async def _check():
            async with AsyncSessionLocal() as session:
                schedule_repo = ScheduleRepository(session)
                
                now = datetime.utcnow()
                future_date = now + timedelta(days=365)
                active_schedules = await schedule_repo.get_due_schedules(future_date, ScheduleStatus.ACTIVE)
                
                executed_count = 0
                
                for schedule in active_schedules:
                    should_execute = False
                    
                    # Convert last_run to offset-naive for comparison
                    last_run = schedule.last_run
                    if last_run and last_run.tzinfo is not None:
                        last_run = last_run.replace(tzinfo=None)
                    
                    if schedule.frequency == ScheduleFrequency.HOURLY:
                        if not last_run or (now - last_run) >= timedelta(hours=1):
                            should_execute = True
                    elif schedule.frequency == ScheduleFrequency.DAILY:
                        if not last_run or (now - last_run) >= timedelta(days=1):
                            should_execute = True
                    elif schedule.frequency == ScheduleFrequency.WEEKLY:
                        if not last_run or (now - last_run) >= timedelta(weeks=1):
                            should_execute = True
                    
                    if should_execute:
                        execute_scheduled_analysis.delay(
                            schedule.id,
                            schedule.stock_id,
                            schedule.user_id,
                            schedule.analysis_type.value if hasattr(schedule.analysis_type, 'value') else str(schedule.analysis_type)
                        )
                        executed_count += 1
                        logger.info(f"Scheduled analysis {schedule.id} queued for execution")
                
                return {
                    "status": "success",
                    "checked": len(active_schedules),
                    "executed": executed_count,
                    "checked_at": now.isoformat(),
                }
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_check())
        return result
        
    except Exception as e:
        logger.error(f"Error checking scheduled analyses: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="fetch_watched_stock_prices")
def fetch_watched_stock_prices():
    """Fetch stock prices for watched stocks - with rate limiting awareness"""
    logger.info("Fetching prices for watched stocks")
    
    try:
        async def _fetch():
            async with AsyncSessionLocal() as session:
                widget_repo = WidgetRepository(session)
                stock_repo = StockRepository(session)
                schedule_repo = ScheduleRepository(session)
                analysis_repo = AnalysisRepository(session)
                
                now = datetime.utcnow()
                future_date = now + timedelta(days=365)
                active_schedules = await schedule_repo.get_due_schedules(future_date, ScheduleStatus.ACTIVE)
                
                stock_symbols = set()
                
                # Get stocks from active schedules
                stock_ids = set(schedule.stock_id for schedule in active_schedules[:10])  # Limit to avoid rate limits
                for stock_id in stock_ids:
                    stock = await stock_repo.get_by_id(stock_id)
                    if stock:
                        stock_symbols.add(stock.symbol)
                
                # Limit total symbols to avoid rate limiting
                stock_symbols = set(list(stock_symbols)[:5])  # Max 5 symbols per cycle
                
                # Space out requests to avoid rate limiting
                fetched_count = 0
                for i, symbol in enumerate(stock_symbols):
                    try:
                        # Add delay between requests
                        if i > 0:
                            import time
                            time.sleep(2)  # 2 second delay between requests
                        
                        fetch_stock_prices.delay(symbol)
                        fetched_count += 1
                    except Exception as e:
                        logger.error(f"Error queuing price fetch for {symbol}: {e}")
                
                logger.info(f"Queued price fetch for {fetched_count} symbols: {list(stock_symbols)}")
                
                return {
                    "status": "success",
                    "symbols": list(stock_symbols),
                    "fetched": fetched_count,
                    "fetched_at": datetime.utcnow().isoformat(),
                }
        
        loop = get_or_create_event_loop()
        result = loop.run_until_complete(_fetch())
        return result
        
    except Exception as e:
        logger.error(f"Error fetching watched stock prices: {e}")
        return {"status": "error", "error": str(e)}
