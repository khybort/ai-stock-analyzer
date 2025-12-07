"""Celery tasks"""
from datetime import datetime, timedelta
from src.infrastructure.scheduler.celery_app import celery_app
from src.infrastructure.messaging.kafka_producer import kafka_producer
from src.infrastructure.database.base import AsyncSessionLocal
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.widget_repository import WidgetRepository
from src.domain.entities.schedule import ScheduleStatus, ScheduleFrequency
import logging
import asyncio

logger = logging.getLogger(__name__)


@celery_app.task(name="execute_scheduled_analysis")
def execute_scheduled_analysis(schedule_id: int, stock_id: int, user_id: int, analysis_type: str):
    """Execute scheduled analysis"""
    logger.info(f"Executing scheduled analysis {schedule_id} for stock {stock_id}")
    
    try:
        # TODO: Import and use analysis service
        # This will be implemented when we connect all layers
        # For now, just publish event
        kafka_producer.publish_schedule_trigger(schedule_id, stock_id)
        
        return {
            "status": "success",
            "schedule_id": schedule_id,
            "executed_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error executing scheduled analysis {schedule_id}: {e}")
        return {
            "status": "error",
            "error": str(e),
        }


@celery_app.task(name="fetch_stock_prices")
def fetch_stock_prices(symbol: str):
    """Fetch stock prices periodically"""
    logger.info(f"Fetching stock prices for {symbol}")
    
    try:
        from src.infrastructure.external.yahoo_finance import YahooFinanceClient
        from src.infrastructure.database.base import AsyncSessionLocal
        from src.infrastructure.database.repositories.stock_repository import StockRepository
        import asyncio
        
        async def _fetch():
            yahoo_client = YahooFinanceClient()
            price_data = await yahoo_client.get_current_price(symbol)
            
            if not price_data:
                return None
            
            async with AsyncSessionLocal() as session:
                stock_repo = StockRepository(session)
                
                # Get or create stock
                from src.domain.value_objects.symbol import Symbol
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
                    
                    # Publish to Kafka
                    kafka_producer.publish_stock_update(symbol, price_data)
                    
                    return price_data
            
            return None
        
        # Run async function
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(_fetch())
        
        return {
            "status": "success",
            "symbol": symbol,
            "fetched_at": datetime.utcnow().isoformat(),
            "price": result.get("price") if result else None,
        }
    except Exception as e:
        logger.error(f"Error fetching stock prices for {symbol}: {e}")
        return {
            "status": "error",
            "error": str(e),
        }


@celery_app.task(name="process_analysis")
def process_analysis(analysis_id: int, stock_id: int, user_id: int, analysis_type: str, prompt: str):
    """Process analysis with LLM"""
    logger.info(f"Processing analysis {analysis_id}")
    
    try:
        from src.infrastructure.database.base import AsyncSessionLocal
        from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
        from src.infrastructure.database.repositories.stock_repository import StockRepository
        from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
        from src.domain.services.stock_analysis_service import StockAnalysisService
        from src.domain.entities.user_api_key import LLMProvider
        from src.infrastructure.external.llm_factory import LLMFactory
        from src.application.use_cases.analyze_stock_use_case import AnalyzeStockUseCase
        import asyncio
        
        async def _process():
            async with AsyncSessionLocal() as session:
                analysis_repo = AnalysisRepository(session)
                stock_repo = StockRepository(session)
                api_key_repo = UserAPIKeyRepository(session)
                analysis_service = StockAnalysisService(analysis_repo)
                
                # Get analysis
                analysis = await analysis_repo.get_by_id(analysis_id)
                if not analysis:
                    raise ValueError(f"Analysis {analysis_id} not found")
                
                # Get stock
                stock = await stock_repo.get_by_id(stock_id)
                if not stock:
                    raise ValueError(f"Stock {stock_id} not found")
                
                # Get user API key (prefer user's key, fallback to local)
                provider = LLMProvider.LOCAL
                api_key = None
                user_key = await api_key_repo.get_by_user_and_provider(user_id, LLMProvider.LOCAL)
                if not user_key:
                    # Try other providers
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
                
                return completed
        
        # Run async function
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(_process())
        
        return {
            "status": "success",
            "analysis_id": analysis_id,
            "processed_at": datetime.utcnow().isoformat(),
        }
    except Exception as e:
        logger.error(f"Error processing analysis {analysis_id}: {e}")
        return {
            "status": "error",
            "error": str(e),
        }


@celery_app.task(name="check_and_execute_schedules")
def check_and_execute_schedules():
    """Check for scheduled analyses and execute them"""
    logger.info("Checking for scheduled analyses to execute")
    
    try:
        async def _check():
            async with AsyncSessionLocal() as session:
                schedule_repo = ScheduleRepository(session)
                
                # Get all active schedules (using get_due_schedules with future date to get all)
                now = datetime.utcnow()
                future_date = now + timedelta(days=365)  # Get all active schedules
                active_schedules = await schedule_repo.get_due_schedules(future_date, ScheduleStatus.ACTIVE)
                
                executed_count = 0
                
                for schedule in active_schedules:
                    # Check if schedule should be executed
                    should_execute = False
                    
                    if schedule.frequency == ScheduleFrequency.HOURLY:
                        # Check if last execution was more than 1 hour ago
                        if not schedule.last_run or (now - schedule.last_run) >= timedelta(hours=1):
                            should_execute = True
                    elif schedule.frequency == ScheduleFrequency.DAILY:
                        # Check if last execution was more than 1 day ago
                        if not schedule.last_run or (now - schedule.last_run) >= timedelta(days=1):
                            should_execute = True
                    elif schedule.frequency == ScheduleFrequency.WEEKLY:
                        # Check if last execution was more than 1 week ago
                        if not schedule.last_run or (now - schedule.last_run) >= timedelta(weeks=1):
                            should_execute = True
                    
                    if should_execute:
                        # Execute the scheduled analysis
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
        
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(_check())
        return result
        
    except Exception as e:
        logger.error(f"Error checking scheduled analyses: {e}")
        return {
            "status": "error",
            "error": str(e),
        }


@celery_app.task(name="fetch_watched_stock_prices")
def fetch_watched_stock_prices():
    """Fetch stock prices for all watched stocks"""
    logger.info("Fetching prices for watched stocks")
    
    try:
        async def _fetch():
            async with AsyncSessionLocal() as session:
                widget_repo = WidgetRepository(session)
                stock_repo = StockRepository(session)
                schedule_repo = ScheduleRepository(session)
                
                # Get unique stock IDs from active schedules
                now = datetime.utcnow()
                future_date = now + timedelta(days=365)
                active_schedules = await schedule_repo.get_due_schedules(future_date, ScheduleStatus.ACTIVE)
                stock_ids = set(schedule.stock_id for schedule in active_schedules)
                
                # Get stock symbols from schedules
                stock_symbols = set()
                for stock_id in stock_ids:
                    stock = await stock_repo.get_by_id(stock_id)
                    if stock:
                        stock_symbols.add(stock.symbol)
                
                # Also get widgets for users with active schedules
                user_ids = set(schedule.user_id for schedule in active_schedules[:20])  # Limit to avoid too many queries
                for user_id in user_ids:
                    user_widgets = await widget_repo.get_by_user_id(user_id)
                    for widget in user_widgets:
                        # Widget config may contain stock symbol
                        if widget.config and isinstance(widget.config, dict):
                            symbol = widget.config.get('stock_symbol') or widget.config.get('symbol')
                            if symbol:
                                stock_symbols.add(symbol)
                
                # Also get symbols from recent analyses (watched stocks)
                from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
                analysis_repo = AnalysisRepository(session)
                # Get analyses from all users (recent ones)
                recent_user_ids = set(schedule.user_id for schedule in active_schedules[:20])
                for user_id in recent_user_ids:
                    user_analyses = await analysis_repo.get_by_user_id(user_id, limit=10, offset=0)
                    for analysis in user_analyses:
                        if analysis.stock_id:
                            stock = await stock_repo.get_by_id(analysis.stock_id)
                            if stock:
                                stock_symbols.add(stock.symbol)
                
                # Fetch prices for each symbol
                fetched_count = 0
                for symbol in stock_symbols:
                    try:
                        fetch_stock_prices.delay(symbol)
                        fetched_count += 1
                    except Exception as e:
                        logger.error(f"Error queuing price fetch for {symbol}: {e}")
                
                logger.info(f"Queued price fetch for {fetched_count} symbols: {list(stock_symbols)[:10]}")
                
                return {
                    "status": "success",
                    "symbols": list(stock_symbols),
                    "fetched": fetched_count,
                    "fetched_at": datetime.utcnow().isoformat(),
                }
        
        loop = asyncio.get_event_loop()
        result = loop.run_until_complete(_fetch())
        return result
        
    except Exception as e:
        logger.error(f"Error fetching watched stock prices: {e}")
        return {
            "status": "error",
            "error": str(e),
        }
