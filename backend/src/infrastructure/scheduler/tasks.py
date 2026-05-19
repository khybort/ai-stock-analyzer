"""Celery tasks - User-focused automations with multi-provider support"""
import asyncio
import logging
from datetime import datetime, timedelta

from src.domain.entities.analysis import AnalysisType
from src.domain.entities.schedule import ScheduleFrequency
from src.domain.entities.user_api_key import LLMProvider
from src.infrastructure.database.base import AsyncSessionLocal
from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
from src.infrastructure.database.repositories.recommendation_repository import (
    RecommendationRepository,
)
from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository
from src.infrastructure.database.repositories.stock_repository import StockRepository
from src.infrastructure.database.repositories.user_api_key_repository import UserAPIKeyRepository
from src.infrastructure.messaging.kafka_producer import kafka_producer
from src.infrastructure.scheduler.celery_app import celery_app

logger = logging.getLogger(__name__)


def run_async(coro):
    """
    Run async coroutine in Celery task context.
    Creates a new event loop for each task to avoid conflicts.

    Each new loop forces SQLAlchemy's async engine to discard its old
    asyncpg pool (which is bound to a previous, now-closed loop) before
    running the coroutine. Without this, repeated celery tasks raise
    "got Future ... attached to a different loop" on first DB access.
    """
    try:
        # Check if there's already a running loop
        try:
            loop = asyncio.get_running_loop()
            # If we're in an async context, we can't use run_until_complete
            # This shouldn't happen in Celery tasks, but handle it gracefully
            logger.warning("Event loop already running, creating new one")
            loop = None
        except RuntimeError:
            loop = None

        # Create new event loop
        if loop is None:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)

        try:
            # NullPool is used in celery workers (see base.py — selected by
            # SERVICE_TYPE env), so connections aren't shared across loops —
            # no manual dispose needed.
            return loop.run_until_complete(coro)
        finally:
            if loop and not loop.is_closed():
                # Cancel all pending tasks
                pending = asyncio.all_tasks(loop)
                for task in pending:
                    task.cancel()
                # Wait for cancellation to complete
                if pending:
                    loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
                loop.close()
                asyncio.set_event_loop(None)
    except Exception as e:
        logger.error(f"Async execution error: {e}", exc_info=True)
        raise


# ============================================================================
# USER-FOCUSED AUTOMATION: Auto-analyze when user views stock
# ============================================================================


@celery_app.task(name="auto_analyze_stock", bind=True, max_retries=3, default_retry_delay=60)
def auto_analyze_stock(self, stock_id: int, user_id: int, symbol: str):
    """
    Automatically create an analysis when user views a stock for the first time.
    Uses all available LLM providers for comprehensive analysis.
    Enhanced with better error handling and retry logic.
    """
    logger.info(f"Auto-analyzing stock {symbol} (ID: {stock_id}) for user {user_id}")

    async def _auto_analyze():
        async with AsyncSessionLocal() as session:
            try:
                analysis_repo = AnalysisRepository(session)
                stock_repo = StockRepository(session)
                api_key_repo = UserAPIKeyRepository(session)

                # Check if user already has an analysis for this stock
                user_analyses = await analysis_repo.get_by_user_id(user_id, limit=100, offset=0)
                existing = [a for a in user_analyses if a.stock_id == stock_id]

                if existing:
                    logger.info(
                        f"User {user_id} already has {len(existing)} analyses for stock {stock_id}"
                    )
                    return {"status": "skipped", "reason": "existing_analysis"}

                # Get stock data
                stock = await stock_repo.get_by_id(stock_id)
                if not stock:
                    logger.warning(f"Stock {stock_id} not found for user {user_id}")
                    return {"status": "error", "reason": "stock_not_found"}

                # Find all available providers for this user
                available_providers = []

                # Check for user-configured API keys
                for p in [LLMProvider.ANTHROPIC, LLMProvider.OPENAI, LLMProvider.GEMINI]:
                    try:
                        key = await api_key_repo.get_by_user_and_provider(user_id, p)
                        if key and key.is_active:
                            available_providers.append((p, key.api_key, key.model_name))
                    except Exception as e:
                        logger.debug(f"Error checking API key for {p}: {e}")

                # System Anthropic fallback (uses settings.ANTHROPIC_API_KEY).
                # Skip if user already has their own Anthropic key.
                if not any(p == LLMProvider.ANTHROPIC for p, _, _ in available_providers):
                    available_providers.append((LLMProvider.ANTHROPIC, None, None))

                provider_priority = {
                    LLMProvider.ANTHROPIC: 1,
                    LLMProvider.OPENAI: 2,
                    LLMProvider.GEMINI: 3,
                }
                available_providers.sort(key=lambda x: provider_priority.get(x[0], 99))

                # Get user risk profile for better analysis
                from src.infrastructure.database.repositories.risk_profile_repository import (
                    RiskProfileRepository,
                )

                risk_repo = RiskProfileRepository(session)
                risk_profile = await risk_repo.get_by_user_id(user_id)

                # Create analyses for all available providers (max 2 for efficiency)
                from src.domain.entities.analysis import Analysis, AnalysisStatus

                created_analyses = []
                for provider_data in available_providers[
                    :2
                ]:  # Max 2 providers for better performance
                    try:
                        if len(provider_data) == 3:
                            provider, api_key, model_name = provider_data
                        else:
                            provider, api_key = provider_data
                            model_name = None

                        # Enhanced prompt with risk profile if available
                        base_prompt = f"Comprehensive analysis for {symbol} using {provider.value}"
                        if risk_profile:
                            profile_parts = []
                            if risk_profile.risk_tolerance:
                                profile_parts.append(
                                    f"User's risk tolerance: {risk_profile.risk_tolerance.value}"
                                )
                            if risk_profile.preferred_sectors:
                                profile_parts.append(
                                    f"Preferred sectors: {risk_profile.preferred_sectors}"
                                )
                            if risk_profile.max_loss_tolerance:
                                profile_parts.append(
                                    f"Max loss tolerance: {risk_profile.max_loss_tolerance}%"
                                )

                            if profile_parts:
                                base_prompt += "\n\nUSER CONTEXT:\n" + "\n".join(profile_parts)

                        analysis = Analysis(
                            id=None,
                            stock_id=stock_id,
                            user_id=user_id,
                            analysis_type=AnalysisType.COMPREHENSIVE,  # Use comprehensive for auto-analysis
                            status=AnalysisStatus.PENDING,
                            result=None,
                            confidence=None,
                            prompt=base_prompt,
                            created_at=datetime.utcnow(),
                        )

                        created = await analysis_repo.create(analysis)
                        created_analyses.append((created, provider, api_key, model_name))
                    except Exception as e:
                        logger.error(f"Error creating analysis with {provider_data[0]}: {e}")
                        continue

                # Queue processing for each provider
                for analysis, provider, api_key, model_name in created_analyses:
                    try:
                        process_analysis_with_provider.delay(
                            analysis_id=analysis.id,
                            stock_id=stock_id,
                            user_id=user_id,
                            analysis_type="comprehensive",
                            provider=provider.value,
                            api_key=api_key,
                            model_name=model_name,
                            prompt=f"Comprehensive analysis for {symbol}",
                        )
                    except Exception as e:
                        logger.error(f"Error queueing analysis {analysis.id}: {e}")

                logger.info(
                    f"Created {len(created_analyses)} analyses for user {user_id}, stock {symbol}"
                )

                return {
                    "status": "success",
                    "analyses_created": len(created_analyses),
                    "providers": [p.value for p, _, _ in available_providers[:3]],
                    "created_at": datetime.utcnow().isoformat(),
                }
            except Exception as e:
                logger.error(f"Error in _auto_analyze for {symbol}: {e}", exc_info=True)
                raise

    try:
        return run_async(_auto_analyze())
    except Exception as e:
        logger.error(f"Error in auto-analyze task for {symbol}: {e}", exc_info=True)
        # Retry on transient errors
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (self.request.retries + 1))
        return {"status": "error", "error": str(e)}


# ============================================================================
# MULTI-PROVIDER ANALYSIS: Process with specific LLM provider
# ============================================================================


@celery_app.task(
    name="process_analysis_with_provider", bind=True, max_retries=3, default_retry_delay=120
)
def process_analysis_with_provider(
    self,
    analysis_id: int,
    stock_id: int,
    user_id: int,
    analysis_type: str,
    provider: str,
    api_key: str = None,
    model_name: str = None,
    prompt: str = None,
):
    """Process analysis with a specific LLM provider - Enhanced with better error handling"""
    logger.info(f"Processing analysis {analysis_id} with provider {provider} for stock {stock_id}")

    async def _process():
        async with AsyncSessionLocal() as session:
            try:
                from src.domain.entities.analysis import AnalysisStatus
                from src.infrastructure.external.llm_factory import LLMFactory

                analysis_repo = AnalysisRepository(session)
                stock_repo = StockRepository(session)

                # Get analysis
                analysis = await analysis_repo.get_by_id(analysis_id)
                if not analysis:
                    raise ValueError(f"Analysis {analysis_id} not found")

                # Skip if already completed or failed
                if analysis.status == AnalysisStatus.COMPLETED:
                    logger.info(f"Analysis {analysis_id} already completed")
                    return {"status": "already_completed"}
                if analysis.status == AnalysisStatus.FAILED and self.request.retries >= 2:
                    logger.warning(f"Analysis {analysis_id} already failed, skipping retry")
                    return {"status": "failed", "reason": "max_retries_reached"}

                # Update status
                analysis.mark_in_progress()
                await analysis_repo.update(analysis)

                # Get stock
                stock = await stock_repo.get_by_id(stock_id)
                if not stock:
                    raise ValueError(f"Stock {stock_id} not found")

                # Get price data with fallback
                price_data = await stock_repo.get_latest_price(stock_id)
                if not price_data:
                    # Fetch fresh price data
                    from src.infrastructure.external.stock_data_factory import get_stock_data_client

                    yahoo_client = get_stock_data_client()
                    fresh_price = await yahoo_client.get_current_price(stock.symbol)
                    if fresh_price:
                        price_entity = yahoo_client.to_stock_price_entity(stock.id, fresh_price)
                        await stock_repo.add_price(price_entity)
                        price_data = price_entity

                # Get additional stock info for richer analysis
                from src.infrastructure.external.stock_data_factory import get_stock_data_client

                yahoo_client = get_stock_data_client()
                stock_info = await yahoo_client.get_stock_info(stock.symbol)

                stock_data = {
                    "symbol": stock.symbol,
                    "name": stock.name,
                    "price": float(price_data.price) if price_data else 0,
                    "volume": price_data.volume if price_data else 0,
                    "sector": stock.sector or (stock_info.get("sector") if stock_info else None),
                    "industry": stock.industry
                    or (stock_info.get("industry") if stock_info else None),
                    "market_cap": stock_info.get("market_cap") if stock_info else None,
                    "pe_ratio": stock_info.get("pe_ratio") if stock_info else None,
                    "dividend_yield": stock_info.get("dividend_yield") if stock_info else None,
                }

                # Analyze with specified provider
                provider_enum = LLMProvider(provider)

                # Resolve the final model name; using a separate local avoids
                # shadowing the enclosing function argument (F823).
                resolved_model = model_name
                if not resolved_model and provider == "gemini":
                    api_key_repo = UserAPIKeyRepository(session)
                    key = await api_key_repo.get_by_user_and_provider(user_id, LLMProvider.GEMINI)
                    if key and key.model_name:
                        resolved_model = key.model_name

                # Get historical data for better analysis (extended to 6 months for better context)
                historical = await yahoo_client.get_historical_data(stock.symbol, "6mo", "1d")
                if historical:
                    stock_data["historical_prices"] = [
                        h["close"] for h in historical[-60:]
                    ]  # Last 60 days for better trend analysis
                    stock_data["price_change_30d"] = (
                        (
                            (historical[-1]["close"] - historical[-30]["close"])
                            / historical[-30]["close"]
                            * 100
                        )
                        if len(historical) >= 30
                        else 0
                    )
                    stock_data["price_change_90d"] = (
                        (
                            (historical[-1]["close"] - historical[-90]["close"])
                            / historical[-90]["close"]
                            * 100
                        )
                        if len(historical) >= 90
                        else 0
                    )

                    # Add volume data
                    if len(historical) > 0:
                        stock_data["avg_volume_30d"] = sum(
                            h.get("volume", 0) for h in historical[-30:]
                        ) / min(30, len(historical))
                        stock_data["recent_volume"] = (
                            historical[-1].get("volume", 0) if historical else 0
                        )

                result = await LLMFactory.analyze_with_provider(
                    provider=provider_enum,
                    symbol=stock.symbol,
                    stock_data=stock_data,
                    analysis_type=analysis_type,
                    api_key=api_key,
                    model_name=resolved_model,
                    prompt=prompt or analysis.prompt,
                )

                # Complete the analysis
                from decimal import Decimal

                confidence = Decimal("0.75")

                if result:
                    result["provider"] = provider
                    result["analysis_type"] = analysis_type
                    # Calculate confidence based on result quality
                    if isinstance(result, dict):
                        if "confidence" in result:
                            confidence = Decimal(str(result["confidence"]))
                        elif "data_quality" in result:
                            confidence = Decimal(str(result["data_quality"]))
                    analysis.complete(result, confidence)
                else:
                    analysis.fail("No result from LLM")

                await analysis_repo.update(analysis)

                # Generate recommendation if successful
                if analysis.status == AnalysisStatus.COMPLETED:
                    try:
                        from src.infrastructure.scheduler.tasks import generate_recommendation

                        generate_recommendation.delay(
                            analysis_id=analysis_id,
                            stock_id=stock_id,
                            user_id=user_id,
                            analysis_result=result,
                        )
                    except Exception as e:
                        logger.warning(f"Failed to queue recommendation generation: {e}")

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
                    "completed_at": datetime.utcnow().isoformat(),
                }
            except Exception as e:
                logger.error(f"Error in _process for analysis {analysis_id}: {e}", exc_info=True)
                raise

    try:
        return run_async(_process())
    except Exception as e:
        err_msg = str(e)
        logger.error(f"Error processing analysis {analysis_id} with {provider}: {err_msg}")

        # Capture the message so the nested coroutine doesn't depend on the
        # except-block binding (which Python deletes once we exit the block).
        async def _mark_failed():
            async with AsyncSessionLocal() as session:
                analysis_repo = AnalysisRepository(session)
                analysis = await analysis_repo.get_by_id(analysis_id)
                if analysis:
                    analysis.fail(err_msg)
                    await analysis_repo.update(analysis)

        try:
            run_async(_mark_failed())
        except Exception:
            pass

        return {"status": "error", "error": err_msg, "provider": provider}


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
                "onboarded_at": datetime.utcnow().isoformat(),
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
    """Generate recommendation after analysis completes - Enhanced with RecommendationEngine"""
    logger.info(f"Generating recommendation for analysis {analysis_id}")

    async def _generate():
        async with AsyncSessionLocal() as session:
            from src.domain.services.recommendation_service import RecommendationService
            from src.infrastructure.services.recommendation_engine import RecommendationEngine

            analysis_repo = AnalysisRepository(session)
            recommendation_repo = RecommendationRepository(session)
            stock_repo = StockRepository(session)

            # Get the completed analysis
            analysis = await analysis_repo.get_by_id(analysis_id)
            if not analysis or not analysis.is_completed():
                logger.warning(f"Analysis {analysis_id} not completed, skipping recommendation")
                return {"status": "skipped", "reason": "analysis_not_completed"}

            # Use RecommendationEngine for intelligent recommendation generation
            recommendation_service = RecommendationService()
            engine = RecommendationEngine(
                recommendation_repository=recommendation_repo,
                stock_repository=stock_repo,
                recommendation_service=recommendation_service,
            )

            # Generate recommendation with user context
            recommendation = await engine.generate_from_analysis(analysis, user_id=user_id)

            if recommendation:
                logger.info(
                    f"Created recommendation {recommendation.id}: {recommendation.recommendation_type.value}"
                )
                return {
                    "status": "success",
                    "recommendation_id": recommendation.id,
                    "type": recommendation.recommendation_type.value,
                    "score": float(recommendation.score),
                    "confidence": float(recommendation.confidence),
                }
            else:
                logger.warning(f"Failed to generate recommendation for analysis {analysis_id}")
                return {"status": "failed", "reason": "engine_returned_none"}

    try:
        return run_async(_generate())
    except Exception as e:
        logger.error(f"Error generating recommendation: {e}", exc_info=True)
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
            from src.domain.entities.analysis import Analysis, AnalysisStatus
            from src.domain.entities.analysis import AnalysisType as AT

            analysis_repo = AnalysisRepository(session)
            schedule_repo = ScheduleRepository(session)
            api_key_repo = UserAPIKeyRepository(session)

            schedule = await schedule_repo.get_by_id(schedule_id)
            if not schedule:
                raise ValueError(f"Schedule {schedule_id} not found")

            # Find available providers
            available_providers = []
            for p in [LLMProvider.ANTHROPIC, LLMProvider.OPENAI, LLMProvider.GEMINI]:
                key = await api_key_repo.get_by_user_and_provider(user_id, p)
                if key:
                    available_providers.append((p, key.api_key, key.model_name))
            # System Anthropic fallback if user has no key
            if not any(p == LLMProvider.ANTHROPIC for p, _, _ in available_providers):
                available_providers.append((LLMProvider.ANTHROPIC, None, None))

            # Create analysis for primary provider
            provider_data = available_providers[0]
            if len(provider_data) == 3:
                provider, api_key, model_name = provider_data
            else:
                provider, api_key = provider_data[:2]
                model_name = None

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
                model_name=model_name,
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
        from src.domain.value_objects.symbol import Symbol
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo_client = get_stock_data_client()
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
        return {
            "status": "success",
            "symbol": symbol,
            "price": result.get("price") if result else None,
        }
    except Exception as e:
        logger.error(f"Error fetching prices for {symbol}: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="fetch_watched_stock_prices")
def fetch_watched_stock_prices():
    """Fetch prices for all watched stocks"""
    logger.info("Fetching prices for watched stocks...")

    async def _fetch_all():
        async with AsyncSessionLocal() as session:
            # Reuse the shared "what stocks does any user care about" helper —
            # union of positions, recently-viewed stocks, and preferred sectors.
            symbols = await get_dynamic_stock_list(session)

        fetched = 0
        for symbol in symbols[:10]:  # Limit to avoid rate limits
            fetch_stock_prices.delay(symbol)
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
def process_analysis(
    analysis_id: int, stock_id: int, user_id: int, analysis_type: str, prompt: str = None
):
    """Process analysis - routes to multi-provider task"""
    return process_analysis_with_provider.delay(
        analysis_id=analysis_id,
        stock_id=stock_id,
        user_id=user_id,
        analysis_type=analysis_type,
        provider="anthropic",
        api_key=None,
        prompt=prompt,
    )


# ============================================================================
# BUILT-IN MARKET SCANNERS - Automatic analysis for all users
# Uses ONLY dynamic data: user watched stocks, positions, and real Yahoo data
# ============================================================================


async def get_dynamic_stock_list(session, user_id: int = None) -> list:
    """
    Get stocks dynamically from:
    1. User watched stocks
    2. User positions
    3. Recently analyzed stocks
    4. User's risk profile preferences
    NO hardcoded lists!
    """
    from sqlalchemy import desc, distinct, select

    from src.infrastructure.database.models.risk_profile import RiskProfileModel
    from src.infrastructure.database.models.stock import StockModel
    from src.infrastructure.database.models.wallet import PositionModel

    symbols = set()

    # 1. Get all stocks from user positions
    query = select(distinct(PositionModel.stock_symbol))
    if user_id:
        query = query.where(PositionModel.user_id == user_id)
    result = await session.execute(query)
    for row in result.fetchall():
        if row[0]:
            symbols.add(row[0])

    # 2. Get watched/recently viewed stocks (most-recently-created first —
    # StockModel doesn't track an updated_at column, so created_at is the
    # closest proxy for "what users have touched lately").
    result = await session.execute(
        select(StockModel.symbol).order_by(desc(StockModel.created_at)).limit(50)
    )
    for row in result.fetchall():
        if row[0]:
            symbols.add(row[0])

    # 3. If user has risk profile, get stocks matching their preferences
    if user_id:
        profile_result = await session.execute(
            select(RiskProfileModel).where(RiskProfileModel.user_id == user_id)
        )
        profile = profile_result.scalar_one_or_none()

        if profile and profile.preferred_sectors:
            # Get stocks from preferred sectors
            preferred = profile.preferred_sectors.split(",")
            sector_result = await session.execute(
                select(StockModel.symbol).where(StockModel.sector.in_(preferred)).limit(20)
            )
            for row in sector_result.fetchall():
                if row[0]:
                    symbols.add(row[0])

    return list(symbols)


async def get_user_risk_level(session, user_id: int) -> str:
    """Get user's risk level from their profile"""
    from sqlalchemy import select

    from src.infrastructure.database.models.risk_profile import RiskProfileModel

    result = await session.execute(
        select(RiskProfileModel).where(RiskProfileModel.user_id == user_id)
    )
    profile = result.scalar_one_or_none()

    if profile:
        return profile.risk_tolerance
    return "moderate"  # Default


async def get_all_user_profiles(session) -> list:
    """Get all users with risk profiles for personalized scanning"""
    from sqlalchemy import select

    from src.infrastructure.database.models.risk_profile import RiskProfileModel

    result = await session.execute(select(RiskProfileModel))
    return result.scalars().all()


async def get_trending_from_yahoo() -> list:
    """Fetch real trending stocks from Yahoo Finance"""
    from src.infrastructure.external.stock_data_factory import get_stock_data_client

    yahoo = get_stock_data_client()

    try:
        # Yahoo Finance trending tickers endpoint
        import aiohttp

        async with aiohttp.ClientSession() as client_session:
            url = "https://query1.finance.yahoo.com/v1/finance/trending/US"
            headers = {"User-Agent": yahoo.USER_AGENT}

            async with client_session.get(url, headers=headers, timeout=10) as response:
                if response.status == 200:
                    data = await response.json()
                    quotes = data.get("finance", {}).get("result", [{}])[0].get("quotes", [])
                    return [q.get("symbol") for q in quotes if q.get("symbol")][:20]
    except Exception as e:
        logger.warning(f"Could not fetch trending from Yahoo: {e}")

    return []


@celery_app.task(name="scan_market_open")
def scan_market_open():
    """
    Market Open Scanner - Runs at 9:30 AM EST
    Analyzes pre-market movers and gap-ups/downs
    Uses DYNAMIC stock list from user data
    """
    logger.info("🔔 Market Open Scanner starting...")

    async def _scan():
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo = get_stock_data_client()
        results = []

        async with AsyncSessionLocal() as session:
            stock_repo = StockRepository(session)
            recommendation_repo = RecommendationRepository(session)

            # Get dynamic stock list
            symbols = await get_dynamic_stock_list(session)
            if not symbols:
                symbols = await get_trending_from_yahoo()

            for symbol in symbols[:10]:  # Limit to avoid rate limits
                try:
                    price_data = await yahoo.get_current_price(symbol)
                    if price_data:
                        # Check for significant move (>2%)
                        if price_data.get("open") and price_data.get("close"):
                            gap = (
                                (price_data["open"] - price_data["close"]) / price_data["close"]
                            ) * 100

                            if abs(gap) > 2:
                                results.append(
                                    {
                                        "symbol": symbol,
                                        "gap_percent": gap,
                                        "direction": "UP" if gap > 0 else "DOWN",
                                    }
                                )

                                # Auto-create signal for all users with positions
                                from decimal import Decimal

                                from src.domain.entities.recommendation import (
                                    Recommendation,
                                    RecommendationType,
                                )

                                rec_type = (
                                    RecommendationType.BUY if gap > 2 else RecommendationType.SELL
                                )

                                # Get stock id
                                from src.domain.value_objects.symbol import Symbol

                                stock = await stock_repo.get_by_symbol(Symbol(symbol))

                                if stock:
                                    rec = Recommendation(
                                        id=None,
                                        stock_id=stock.id,
                                        user_id=None,  # System recommendation
                                        recommendation_type=rec_type,
                                        score=Decimal("8.0") if abs(gap) > 3 else Decimal("7.0"),
                                        reasoning=f"Market open gap {'up' if gap > 0 else 'down'} {abs(gap):.1f}%",
                                        confidence=Decimal("0.80"),
                                        created_at=datetime.utcnow(),
                                    )
                                    await recommendation_repo.create(rec)

                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.error(f"Error scanning {symbol}: {e}")

        logger.info(f"📊 Market Open: Found {len(results)} significant movers")
        return {"status": "success", "movers": results}

    try:
        return run_async(_scan())
    except Exception as e:
        logger.error(f"Market open scan error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="scan_market_close")
def scan_market_close():
    """
    Market Close Scanner - Runs at 4:00 PM EST
    Summarizes day's performance - uses DYNAMIC stock list
    """
    logger.info("🔔 Market Close Scanner starting...")

    async def _scan():
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo = get_stock_data_client()
        results = {"gainers": [], "losers": [], "summary": {}}

        async with AsyncSessionLocal() as session:
            symbols = await get_dynamic_stock_list(session)
            if not symbols:
                symbols = await get_trending_from_yahoo()

        for symbol in symbols[:15]:
            try:
                price_data = await yahoo.get_current_price(symbol)
                if price_data and price_data.get("open"):
                    change = ((price_data["price"] - price_data["open"]) / price_data["open"]) * 100

                    entry = {"symbol": symbol, "change": change, "price": price_data["price"]}

                    if change > 2:
                        results["gainers"].append(entry)
                    elif change < -2:
                        results["losers"].append(entry)

                await asyncio.sleep(0.3)
            except Exception as e:
                logger.error(f"Error closing scan {symbol}: {e}")

        results["gainers"].sort(key=lambda x: x["change"], reverse=True)
        results["losers"].sort(key=lambda x: x["change"])

        logger.info(
            f"📊 Market Close: {len(results['gainers'])} gainers, {len(results['losers'])} losers"
        )
        return {"status": "success", **results}

    try:
        return run_async(_scan())
    except Exception as e:
        logger.error(f"Market close scan error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="scan_top_movers")
def scan_top_movers():
    """
    Top Movers Scanner - Runs every 2 hours
    Uses DYNAMIC stock list from user positions and watched stocks
    """
    logger.info("📈 Top Movers Scanner starting...")

    async def _scan():
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo = get_stock_data_client()
        movers = []

        async with AsyncSessionLocal() as session:
            stock_repo = StockRepository(session)

            # Get dynamic stock list
            symbols = await get_dynamic_stock_list(session)
            if not symbols:
                symbols = await get_trending_from_yahoo()

            for symbol in symbols[:12]:
                try:
                    price_data = await yahoo.get_current_price(symbol)
                    if price_data:
                        change = 0
                        if price_data.get("open") and price_data["open"] > 0:
                            change = (
                                (price_data["price"] - price_data["open"]) / price_data["open"]
                            ) * 100

                        if abs(change) > 1.5:
                            movers.append(
                                {
                                    "symbol": symbol,
                                    "price": price_data["price"],
                                    "change": change,
                                    "volume": price_data.get("volume", 0),
                                }
                            )

                            # Trigger auto-analysis for significant movers
                            if abs(change) > 3:
                                from src.domain.value_objects.symbol import Symbol

                                stock = await stock_repo.get_by_symbol(Symbol(symbol))
                                if stock:
                                    # Queue analysis for all active users watching this stock
                                    logger.info(
                                        f"🚀 Queuing analysis for {symbol} ({change:.1f}% move)"
                                    )

                    await asyncio.sleep(0.4)
                except Exception as e:
                    logger.error(f"Error scanning mover {symbol}: {e}")

        movers.sort(key=lambda x: abs(x["change"]), reverse=True)
        logger.info(f"📈 Found {len(movers)} top movers")
        return {"status": "success", "movers": movers[:10]}

    try:
        return run_async(_scan())
    except Exception as e:
        logger.error(f"Top movers scan error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="portfolio_watchdog")
def portfolio_watchdog():
    """
    Portfolio Watchdog - Runs every 30 min
    Monitors user positions based on their RISK PROFILE
    Conservative users get alerts at -3%, Aggressive at -10%
    """
    logger.info("🐕 Portfolio Watchdog starting...")

    async def _watch():
        from sqlalchemy import distinct, select

        from src.infrastructure.database.models.wallet import PositionModel
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo = get_stock_data_client()
        alerts = []

        # Risk-based alert thresholds
        ALERT_THRESHOLDS = {
            "very_conservative": {"loss": -2, "gain": 5},
            "conservative": {"loss": -3, "gain": 8},
            "moderate": {"loss": -5, "gain": 10},
            "aggressive": {"loss": -8, "gain": 15},
            "very_aggressive": {"loss": -10, "gain": 20},
        }

        async with AsyncSessionLocal() as session:
            # Get all user profiles for personalized alerts
            profiles = await get_all_user_profiles(session)
            profile_map = {p.user_id: p.risk_tolerance for p in profiles}

            # Get all unique symbols from positions
            result = await session.execute(select(distinct(PositionModel.stock_symbol)))
            symbols = [row[0] for row in result.fetchall()]

            recommendation_repo = RecommendationRepository(session)
            stock_repo = StockRepository(session)

            for symbol in symbols[:20]:  # Limit
                try:
                    price_data = await yahoo.get_current_price(symbol)
                    if price_data and price_data.get("open"):
                        change = (
                            (price_data["price"] - price_data["open"]) / price_data["open"]
                        ) * 100

                        # Alert on >3% move
                        if abs(change) > 3:
                            alerts.append(
                                {
                                    "symbol": symbol,
                                    "change": change,
                                    "price": price_data["price"],
                                    "alert_type": "GAIN" if change > 0 else "LOSS",
                                }
                            )

                            # Create urgent recommendation
                            from decimal import Decimal

                            from src.domain.entities.recommendation import (
                                Recommendation,
                                RecommendationType,
                            )
                            from src.domain.value_objects.symbol import Symbol

                            stock = await stock_repo.get_by_symbol(Symbol(symbol))
                            if stock:
                                rec_type = (
                                    RecommendationType.SELL
                                    if change < -5
                                    else (
                                        RecommendationType.BUY
                                        if change > 5
                                        else RecommendationType.HOLD
                                    )
                                )

                                rec = Recommendation(
                                    id=None,
                                    stock_id=stock.id,
                                    user_id=None,
                                    recommendation_type=rec_type,
                                    score=Decimal("8.5") if abs(change) > 5 else Decimal("7.5"),
                                    reasoning=f"Portfolio Alert: {symbol} moved {change:.1f}% today",
                                    confidence=Decimal("0.85"),
                                    created_at=datetime.utcnow(),
                                )
                                await recommendation_repo.create(rec)

                    await asyncio.sleep(0.3)
                except Exception as e:
                    logger.error(f"Watchdog error for {symbol}: {e}")

        logger.info(f"🐕 Watchdog: {len(alerts)} alerts generated")
        return {"status": "success", "alerts": alerts}

    try:
        return run_async(_watch())
    except Exception as e:
        logger.error(f"Watchdog error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="analyze_trending_stocks")
def analyze_trending_stocks():
    """
    Trending Stocks Analysis - Runs every 4 hours
    AI analysis on user's watched/position stocks + real Yahoo trending
    """
    logger.info("🔥 Trending Stocks Analysis starting...")

    async def _analyze():
        async with AsyncSessionLocal() as session:
            from src.domain.value_objects.symbol import Symbol

            stock_repo = StockRepository(session)
            UserAPIKeyRepository(session)

            analyzed = []

            # Get dynamic symbols from multiple sources for better coverage
            symbols = await get_dynamic_stock_list(session)
            trending = await get_trending_from_yahoo()

            # Also get from market screener for comprehensive coverage
            try:
                from src.infrastructure.external.market_screener import market_screener

                gainers = await market_screener.get_day_gainers(count=10)
                gainer_symbols = [s["symbol"] for s in gainers]
            except Exception as e:
                logger.debug(f"Could not fetch gainers: {e}")
                gainer_symbols = []

            # Combine and deduplicate, prioritize trending and gainers
            all_symbols = list(set(trending + gainer_symbols + symbols))[:12]  # Increased to 12

            for symbol in all_symbols:
                try:
                    stock = await stock_repo.get_by_symbol(Symbol(symbol))
                    if not stock:
                        from src.infrastructure.external.stock_data_factory import (
                            get_stock_data_client,
                        )

                        yahoo = get_stock_data_client()
                        info = await yahoo.get_stock_info(symbol)
                        if info:
                            stock = yahoo.to_stock_entity(symbol, info)
                            stock = await stock_repo.create(stock)

                    if stock:
                        # Queue analysis with local LLM (no API key needed)
                        from src.domain.entities.analysis import Analysis, AnalysisStatus

                        analysis_repo = AnalysisRepository(session)

                        analysis = Analysis(
                            id=None,
                            stock_id=stock.id,
                            user_id=None,  # System analysis
                            analysis_type=AnalysisType.TECHNICAL,
                            status=AnalysisStatus.PENDING,
                            result=None,
                            confidence=None,
                            prompt=f"Trending stock technical analysis for {symbol}",
                            created_at=datetime.utcnow(),
                        )

                        created = await analysis_repo.create(analysis)

                        process_analysis_with_provider.delay(
                            analysis_id=created.id,
                            stock_id=stock.id,
                            user_id=0,  # System
                            analysis_type="technical",
                            provider="anthropic",
                            api_key=None,
                        )

                        analyzed.append(symbol)

                    await asyncio.sleep(1)
                except Exception as e:
                    logger.error(f"Trending analysis error for {symbol}: {e}")

        logger.info(f"🔥 Analyzed {len(analyzed)} trending stocks")
        return {"status": "success", "analyzed": analyzed}

    try:
        return run_async(_analyze())
    except Exception as e:
        logger.error(f"Trending analysis error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="generate_daily_summary")
def generate_daily_summary():
    """
    Daily Market Summary - Runs at 5 PM EST
    Generates summary based on user's stocks + real trending
    """
    logger.info("📝 Generating Daily Market Summary...")

    async def _generate():
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo = get_stock_data_client()
        summary = {
            "date": datetime.utcnow().strftime("%Y-%m-%d"),
            "top_gainers": [],
            "top_losers": [],
            "most_active": [],
            "market_sentiment": "neutral",
        }

        gainers_count = 0
        losers_count = 0

        # Get dynamic symbols
        async with AsyncSessionLocal() as session:
            symbols = await get_dynamic_stock_list(session)
            trending = await get_trending_from_yahoo()
            all_symbols = list(set(symbols + trending))[:20]

        for symbol in all_symbols:
            try:
                price_data = await yahoo.get_current_price(symbol)
                if price_data and price_data.get("open"):
                    change = ((price_data["price"] - price_data["open"]) / price_data["open"]) * 100

                    entry = {
                        "symbol": symbol,
                        "price": price_data["price"],
                        "change": round(change, 2),
                        "volume": price_data.get("volume", 0),
                    }

                    if change > 0:
                        gainers_count += 1
                        if change > 1:
                            summary["top_gainers"].append(entry)
                    else:
                        losers_count += 1
                        if change < -1:
                            summary["top_losers"].append(entry)

                await asyncio.sleep(0.3)
            except Exception as e:
                logger.error(f"Summary error for {symbol}: {e}")

        summary["top_gainers"].sort(key=lambda x: x["change"], reverse=True)
        summary["top_losers"].sort(key=lambda x: x["change"])
        summary["top_gainers"] = summary["top_gainers"][:5]
        summary["top_losers"] = summary["top_losers"][:5]

        # Determine market sentiment
        if gainers_count > losers_count * 1.5:
            summary["market_sentiment"] = "bullish"
        elif losers_count > gainers_count * 1.5:
            summary["market_sentiment"] = "bearish"

        logger.info(f"📝 Daily Summary: {summary['market_sentiment']} sentiment")

        # Store summary in Kafka for real-time updates
        kafka_producer.publish_market_update({"type": "daily_summary", "data": summary})

        return {"status": "success", "summary": summary}

    try:
        return run_async(_generate())
    except Exception as e:
        logger.error(f"Daily summary error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="generate_weekly_report")
def generate_weekly_report():
    """
    Weekly Portfolio Report - Runs Sunday 8 PM
    Generates weekly performance reports for users
    """
    logger.info("📊 Generating Weekly Reports...")

    async def _generate():
        from sqlalchemy import select

        from src.infrastructure.database.models.wallet import WalletModel

        async with AsyncSessionLocal() as session:
            # Get all wallets with positions
            result = await session.execute(select(WalletModel))
            wallets = result.scalars().all()

            reports_generated = 0

            for wallet in wallets:
                try:
                    # Calculate weekly performance
                    # This would be enhanced with historical data
                    reports_generated += 1
                except Exception as e:
                    logger.error(f"Report error for wallet {wallet.id}: {e}")

        logger.info(f"📊 Generated {reports_generated} weekly reports")
        return {"status": "success", "reports": reports_generated}

    try:
        return run_async(_generate())
    except Exception as e:
        logger.error(f"Weekly report error: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="check_price_alerts")
def check_price_alerts():
    """
    Price Alerts Check - Runs every 5 minutes
    Checks user-defined price alerts and triggers notifications
    """
    logger.info("🔔 Checking Price Alerts...")

    async def _check():
        # This would check a price_alerts table and trigger notifications
        # For now, we check portfolio positions for stop-loss/take-profit levels

        from sqlalchemy import select

        from src.infrastructure.database.models.wallet import PositionModel
        from src.infrastructure.external.stock_data_factory import get_stock_data_client

        yahoo = get_stock_data_client()
        triggered = []

        async with AsyncSessionLocal() as session:
            result = await session.execute(select(PositionModel))
            positions = result.scalars().all()

            checked_symbols = set()

            for position in positions:
                if position.stock_symbol in checked_symbols:
                    continue
                checked_symbols.add(position.stock_symbol)

                try:
                    price_data = await yahoo.get_current_price(position.stock_symbol)
                    if price_data:
                        current_price = price_data["price"]
                        avg_cost = float(position.average_cost)

                        pnl_percent = ((current_price - avg_cost) / avg_cost) * 100

                        # Auto alerts at -10% and +20%
                        if pnl_percent <= -10:
                            triggered.append(
                                {
                                    "symbol": position.stock_symbol,
                                    "type": "STOP_LOSS",
                                    "pnl": pnl_percent,
                                    "price": current_price,
                                }
                            )
                        elif pnl_percent >= 20:
                            triggered.append(
                                {
                                    "symbol": position.stock_symbol,
                                    "type": "TAKE_PROFIT",
                                    "pnl": pnl_percent,
                                    "price": current_price,
                                }
                            )

                    await asyncio.sleep(0.2)
                except Exception as e:
                    logger.error(f"Alert check error for {position.stock_symbol}: {e}")

        if triggered:
            logger.info(f"🔔 {len(triggered)} price alerts triggered")
            kafka_producer.publish_market_update({"type": "price_alerts", "alerts": triggered})

        return {"status": "success", "triggered": len(triggered), "alerts": triggered}

    try:
        return run_async(_check())
    except Exception as e:
        logger.error(f"Price alerts error: {e}")
        return {"status": "error", "error": str(e)}


# ============================================================================
# BACKTESTING TASK
# ============================================================================


@celery_app.task(name="run_backtest_task", bind=True, max_retries=2, default_retry_delay=30)
def run_backtest_task(
    self,
    symbol: str,
    strategy: str,
    params: dict,
    start_date: str,
    end_date: str,
):
    """
    Run a backtest in a Celery worker.

    Parameters are plain JSON-serialisable types so Celery can serialise them.
    Returns a dict that matches BacktestResult.to_dict() on success, or
    {"status": "error", "error": "<message>"} on failure.

    The Celery result backend (Redis) stores the return value; the GET endpoint
    reads it via AsyncResult(task_id).result.
    """
    logger.info(
        "run_backtest_task: symbol=%s strategy=%s start=%s end=%s",
        symbol,
        strategy,
        start_date,
        end_date,
    )

    from datetime import date as _date

    from src.application.use_cases.run_backtest_use_case import RunBacktestUseCase
    from src.domain.entities.backtest import BacktestRequest, StrategyType
    from src.infrastructure.external.backtesting_service import BacktestingService
    from src.infrastructure.external.stock_data_factory import get_stock_data_client

    async def _run() -> dict:
        request = BacktestRequest(
            symbol=symbol,
            strategy=StrategyType(strategy),
            start_date=_date.fromisoformat(start_date),
            end_date=_date.fromisoformat(end_date),
            params=params or {},
        )
        client = get_stock_data_client()
        svc = BacktestingService()
        use_case = RunBacktestUseCase(stock_data_client=client, backtesting_service=svc)
        result = await use_case.execute(request)
        return result.to_dict()

    try:
        return run_async(_run())
    except Exception as exc:
        logger.error("run_backtest_task failed for %s: %s", symbol, exc, exc_info=True)
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=30 * (self.request.retries + 1))
        return {"status": "error", "error": str(exc)}


# ============================================================================
# NEWS INGESTION + SENTIMENT
# ============================================================================


@celery_app.task(name="fetch_news_for_watched_stocks", bind=True, max_retries=2)
def fetch_news_for_watched_stocks(self):
    """Hourly: queue news fetch for each symbol in the dynamic watch list."""
    logger.info("📰 Scheduling news fetch for watched stocks...")

    async def _schedule():
        async with AsyncSessionLocal() as session:
            symbols = await get_dynamic_stock_list(session)
        from src.config import settings as cfg

        capped = symbols[: cfg.NEWS_MAX_SYMBOLS_PER_RUN]
        for symbol in capped:
            try:
                fetch_news_for_symbol.delay(symbol, include_brave=False)
            except Exception as e:
                logger.warning(f"Failed to queue news fetch for {symbol}: {e}")
        return {"scheduled": len(capped), "total_candidates": len(symbols)}

    try:
        return run_async(_schedule())
    except Exception as e:
        logger.error(f"fetch_news_for_watched_stocks error: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}


@celery_app.task(name="fetch_news_for_symbol", bind=True, max_retries=2, default_retry_delay=60)
def fetch_news_for_symbol(self, symbol: str, include_brave: bool = False):
    """Fetch articles for `symbol` from the configured news provider (and Brave
    when explicitly requested, e.g. user-triggered on-demand fetch).
    Persists via NewsRepository.upsert and then queues sentiment analysis.
    """
    logger.info(f"📰 Fetching news for {symbol} (brave={include_brave})")

    async def _fetch():
        from decimal import Decimal

        from src.config import settings as cfg
        from src.domain.entities.news import NewsArticle, sentiment_from_score
        from src.domain.value_objects.symbol import Symbol
        from src.infrastructure.database.repositories.news_repository import NewsRepository
        from src.infrastructure.external.brave_search_client import brave_client_factory
        from src.infrastructure.external.news_api_client import news_client_factory

        async with AsyncSessionLocal() as session:
            stock_repo = StockRepository(session)
            news_repo = NewsRepository(session)

            stock = await stock_repo.get_by_symbol(Symbol(symbol))
            if not stock or stock.id is None:
                logger.warning(f"Stock {symbol} not found in DB — cannot persist news")
                return {"status": "skipped", "reason": "stock_not_found", "symbol": symbol}

            # 1. Structured news provider (Marketaux / Finnhub)
            raw_articles: list[dict] = []
            news_client = news_client_factory()
            if news_client is not None:
                try:
                    raw_articles.extend(
                        await news_client.fetch_for_symbol(
                            symbol, limit=cfg.NEWS_MAX_ARTICLES_PER_STOCK
                        )
                    )
                except Exception as e:
                    logger.warning(f"News provider fetch failed for {symbol}: {e}")

            # 2. Brave Search (opt-in: only on-demand to stay under 2k/month)
            if include_brave and cfg.BRAVE_SEARCH_ENABLED:
                brave = brave_client_factory()
                if brave is not None:
                    company = (stock.name or "").strip()
                    query = f"{symbol} {company} stock" if company else f"{symbol} stock"
                    try:
                        raw_articles.extend(
                            await brave.search_news(query, count=cfg.BRAVE_RESULTS_PER_QUERY)
                        )
                    except Exception as e:
                        logger.warning(f"Brave search failed for {symbol}: {e}")

            # 3. Dedupe by URL across providers (keep the entry with a real sentiment_score).
            by_url: dict[str, dict] = {}
            for art in raw_articles:
                url = (art.get("url") or "").strip()
                if not url:
                    continue
                existing = by_url.get(url)
                if existing is None or (
                    existing.get("sentiment_score") is None
                    and art.get("sentiment_score") is not None
                ):
                    by_url[url] = art

            saved = 0
            for art in by_url.values():
                try:
                    score = art.get("sentiment_score")
                    score_dec = Decimal(str(round(float(score), 4))) if score is not None else None
                    entity = NewsArticle(
                        id=None,
                        stock_id=stock.id,
                        external_id=str(art.get("external_id") or art.get("url") or "")[:512],
                        title=(art.get("title") or "")[:512],
                        url=(art.get("url") or "")[:1024],
                        source=(art.get("source") or "unknown")[:128],
                        published_at=art.get("published_at"),
                        summary=art.get("summary"),
                        sentiment=sentiment_from_score(float(score) if score is not None else None),
                        sentiment_score=score_dec,
                        relevance_score=None,
                        raw_provider=art.get("raw_provider", "unknown"),
                    )
                    if not entity.external_id or not entity.url or not entity.title:
                        continue
                    await news_repo.upsert(entity)
                    saved += 1
                except Exception as e:
                    logger.debug(f"Failed to persist article for {symbol}: {e}")

            await session.commit()

        # Queue LLM-driven sentiment summary if we saved anything.
        if saved > 0:
            try:
                analyze_news_sentiment_task.delay(stock_id=stock.id, symbol=symbol)
            except Exception as e:
                logger.warning(f"Failed to queue news sentiment analysis for {symbol}: {e}")

        return {"status": "success", "symbol": symbol, "saved": saved, "fetched": len(by_url)}

    try:
        return run_async(_fetch())
    except Exception as e:
        logger.error(f"fetch_news_for_symbol error for {symbol}: {e}", exc_info=True)
        return {"status": "error", "error": str(e), "symbol": symbol}


# ============================================================================
# LIVE SIGNAL DISCOVERY PIPELINE
# ============================================================================


@celery_app.task(name="discover_market_signals", bind=True, max_retries=1)
def discover_market_signals(self):
    """Top-level signal discovery: assemble universe, fan-out evaluations."""
    logger.info("🎯 Signal discovery cycle starting...")

    async def _run():
        from src.config import settings as cfg
        from src.infrastructure.services.signal_generator import discover_candidates

        if not cfg.SIGNAL_DISCOVERY_ENABLED:
            return {"status": "disabled"}

        async with AsyncSessionLocal() as session:
            symbols = await discover_candidates(session)

        if not symbols:
            return {"status": "skipped", "reason": "empty_universe"}

        # Cap evaluation count to a reasonable bound (avoids worker storms);
        # we won't emit more than SIGNAL_MAX_EMITTED_PER_CYCLE anyway.
        for symbol in symbols:
            try:
                evaluate_signal_candidate.delay(symbol)
            except Exception as e:
                logger.warning(f"Failed to queue signal evaluation for {symbol}: {e}")
        logger.info(f"🎯 Signal discovery: {len(symbols)} candidates queued")
        return {"status": "success", "candidates": len(symbols)}

    try:
        return run_async(_run())
    except Exception as e:
        logger.error(f"discover_market_signals error: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}


@celery_app.task(name="evaluate_signal_candidate", bind=True, max_retries=1, default_retry_delay=30)
def evaluate_signal_candidate(self, symbol: str):
    """Evaluate one symbol; persist + publish signal if it passes the gate."""

    async def _run():
        from src.config import settings as cfg
        from src.infrastructure.services.signal_generator import evaluate_symbol

        # Smooth Yahoo request cadence across the fan-out
        await asyncio.sleep(cfg.SIGNAL_PER_SYMBOL_DELAY_SEC)

        async with AsyncSessionLocal() as session:
            try:
                rec, gate, evaluation = await evaluate_symbol(session, symbol)
            except Exception as e:
                logger.warning(f"evaluate_symbol({symbol}) raised: {e}")
                return {"status": "error", "symbol": symbol, "error": str(e)}

        if rec is None:
            reason = gate.reason if gate else "unknown"
            logger.debug(f"Evaluated {symbol}: → gated ({reason})")
            return {"status": "gated", "symbol": symbol, "reason": reason}

        logger.info(
            f"✅ Signal {rec.recommendation_type.value.upper()} {symbol}: "
            f"score={float(rec.score):.1f} confidence={float(rec.confidence):.2f}"
        )

        # Publish to Kafka so connected dashboards refresh
        try:
            kafka_producer.publish_signal_generated(
                symbol,
                {
                    "id": rec.id,
                    "symbol": symbol,
                    "signal_type": rec.recommendation_type.value,
                    "score": float(rec.score),
                    "confidence": float(rec.confidence),
                    "reasoning": rec.reasoning,
                    "created_at": rec.created_at.isoformat() if rec.created_at else None,
                },
            )
        except Exception as e:
            logger.debug(f"kafka publish failed for {symbol}: {e}")

        return {
            "status": "success",
            "symbol": symbol,
            "signal_type": rec.recommendation_type.value,
            "score": float(rec.score),
            "confidence": float(rec.confidence),
        }

    try:
        return run_async(_run())
    except Exception as e:
        logger.error(f"evaluate_signal_candidate({symbol}) error: {e}", exc_info=True)
        return {"status": "error", "symbol": symbol, "error": str(e)}


@celery_app.task(name="enrich_top_signals_with_llm", bind=True, max_retries=1)
def enrich_top_signals_with_llm(self, lookback_minutes: int = 30):
    """LLM-narrate the top-N freshest system signals.

    Pulls the most recent system recommendations (user_id IS NULL) created in
    the last `lookback_minutes` and updates their reasoning with a 2-3
    sentence narrative produced by Anthropic with web_search.
    """

    async def _run():
        from src.config import settings as cfg

        if cfg.SIGNAL_LLM_ENRICH_TOP_N <= 0 or not cfg.ANTHROPIC_API_KEY:
            return {"status": "skipped"}

        from datetime import datetime, timedelta

        from sqlalchemy import desc, select

        from src.infrastructure.database.models.recommendation import RecommendationModel
        from src.infrastructure.database.repositories.recommendation_repository import (
            RecommendationRepository,
        )
        from src.infrastructure.database.repositories.stock_repository import StockRepository
        from src.infrastructure.external.llm_client import LLMClient

        cutoff = datetime.utcnow() - timedelta(minutes=lookback_minutes)

        async with AsyncSessionLocal() as session:
            rec_repo = RecommendationRepository(session)
            stock_repo = StockRepository(session)

            stmt = (
                select(RecommendationModel)
                .where(
                    RecommendationModel.user_id.is_(None),
                    RecommendationModel.created_at >= cutoff,
                )
                .order_by(desc(RecommendationModel.confidence), desc(RecommendationModel.score))
                .limit(cfg.SIGNAL_LLM_ENRICH_TOP_N)
            )
            result = await session.execute(stmt)
            top_models = result.scalars().all()

            llm = LLMClient(provider="anthropic")
            updated = 0
            for model in top_models:
                stock = await stock_repo.get_by_id(model.stock_id)
                if not stock:
                    continue
                snippet = (model.reasoning or "")[:400]
                system_prompt = (
                    "You are a concise market analyst. Given a technical signal "
                    "summary, write a 2-3 sentence narrative explaining likely "
                    "drivers (catalysts, sector context). Reply in plain text, "
                    "no JSON, no markdown."
                )
                user_prompt = (
                    f"Symbol: {stock.symbol} ({stock.name})\n"
                    f"Signal: {model.recommendation_type.upper() if isinstance(model.recommendation_type, str) else model.recommendation_type.value.upper()}\n"
                    f"Score: {float(model.score):.0f}/100, Confidence: {float(model.confidence):.2f}\n"
                    f"Technical summary: {snippet}\n\n"
                    "Optionally use web_search to verify a recent catalyst."
                )
                try:
                    enriched = await llm._analyze_with_anthropic(
                        system_prompt,
                        user_prompt,
                        enable_web_search=cfg.NEWS_ANALYSIS_ENABLE_WEB_SEARCH,
                    )
                    narrative = None
                    if isinstance(enriched, dict):
                        narrative = enriched.get("analysis") or enriched.get("summary")
                    if narrative and isinstance(narrative, str):
                        merged = f"{snippet}\n\nAnalyst note: {narrative.strip()}"
                        # Update the existing recommendation
                        rec_entity = await rec_repo.get_by_id(model.id)
                        if rec_entity:
                            rec_entity.reasoning = merged[:2000]
                            await rec_repo.update(rec_entity)
                            updated += 1
                except Exception as e:
                    logger.debug(f"LLM enrich failed for {stock.symbol}: {e}")
                    continue

            await session.commit()
            return {"status": "success", "updated": updated, "candidates": len(top_models)}

    try:
        return run_async(_run())
    except Exception as e:
        logger.error(f"enrich_top_signals_with_llm error: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}


@celery_app.task(
    name="analyze_news_sentiment_task", bind=True, max_retries=2, default_retry_delay=120
)
def analyze_news_sentiment_task(self, stock_id: int, symbol: str):
    """LLM summarizes recent articles + emits an aggregate news signal."""
    logger.info(f"📰 Analyzing news sentiment for {symbol} (stock_id={stock_id})")

    async def _analyze():
        from src.config import settings as cfg
        from src.domain.entities.user_api_key import LLMProvider
        from src.infrastructure.database.repositories.news_repository import NewsRepository
        from src.infrastructure.external.llm_factory import LLMFactory

        async with AsyncSessionLocal() as session:
            news_repo = NewsRepository(session)
            articles = await news_repo.get_by_stock_id(stock_id, limit=10)

        if not articles:
            return {"status": "skipped", "reason": "no_articles"}

        article_dicts = [
            {
                "external_id": a.external_id,
                "title": a.title,
                "url": a.url,
                "source": a.source,
                "published_at": a.published_at.isoformat() if a.published_at else None,
            }
            for a in articles
        ]

        # Use the news-specific helper on the Anthropic client. Falls back via
        # LLMFactory to other providers if Anthropic key is missing.
        result: dict | None = None
        try:
            from src.infrastructure.external.llm_client import LLMClient

            if not cfg.ANTHROPIC_API_KEY and not cfg.OPENAI_API_KEY:
                logger.info("No LLM keys configured — skipping news sentiment analysis")
                return {"status": "skipped", "reason": "no_llm_key"}

            client = (
                LLMFactory.create_client(LLMProvider.ANTHROPIC)
                if cfg.ANTHROPIC_API_KEY
                else LLMFactory.create_client(LLMProvider.OPENAI)
            )
            if isinstance(client, LLMClient):
                result = await client.analyze_news_sentiment(
                    symbol=symbol,
                    articles=article_dicts,
                    enable_web_search=cfg.NEWS_ANALYSIS_ENABLE_WEB_SEARCH,
                )
        except Exception as e:
            logger.warning(f"news sentiment LLM failed for {symbol}: {e}")
            return {"status": "error", "error": str(e)}

        if not result:
            return {"status": "error", "reason": "no_result"}

        # Emit Kafka signal so dashboard/realtime services can pick it up.
        try:
            kafka_producer.publish_market_update(
                {
                    "type": "news_signal",
                    "symbol": symbol,
                    "sentiment": result.get("sentiment", "neutral"),
                    "sentiment_score": result.get("sentiment_score"),
                    "summary": result.get("summary"),
                    "confidence": result.get("confidence"),
                    "article_count": len(articles),
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
        except Exception as e:
            logger.debug(f"Kafka news_signal publish failed: {e}")

        return {
            "status": "success",
            "symbol": symbol,
            "sentiment": result.get("sentiment"),
            "score": result.get("sentiment_score"),
        }

    try:
        return run_async(_analyze())
    except Exception as e:
        logger.error(f"analyze_news_sentiment_task error for {symbol}: {e}", exc_info=True)
        return {"status": "error", "error": str(e)}


# ============================================================================
# OBSERVABILITY: push LLM metrics to Grafana Cloud
# ============================================================================


@celery_app.task(name="push_llm_metrics_to_grafana_cloud")
def push_llm_metrics_to_grafana_cloud():
    """Push backend + worker prometheus samples to Grafana Cloud.

    Scheduled every minute by celery beat. No-op when GRAFANA_CLOUD_*
    settings are unset, so safe to keep enabled across environments.
    """
    from src.infrastructure.observability.remote_write import push_to_grafana_cloud

    try:
        run_async(push_to_grafana_cloud())
        return {"status": "ok"}
    except Exception as e:
        logger.warning(f"Grafana Cloud push task error: {e}")
        return {"status": "error", "error": str(e)}
