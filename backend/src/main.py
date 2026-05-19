"""Main FastAPI application"""
import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.config import settings
from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.logging_config import setup_logging
from src.infrastructure.messaging.kafka_producer import kafka_producer
from src.presentation.api import router as api_router
from src.presentation.middleware.error_handler import (
    exception_handler,
    http_exception_handler,
    validation_exception_handler,
)

# Setup logging
logger = setup_logging()


async def _consume_kafka_loop(consumer):
    """Pump Kafka messages on the main FastAPI event loop.

    Why not a thread: a synchronous `for message in consumer:` loop runs in
    a non-daemon thread, which keeps the process alive when uvicorn --reload
    tries to restart on code change. That made the API freeze for the entire
    grace period while the new worker waited for the old one to die.

    Polling in 200ms chunks via asyncio.to_thread lets us cleanly cancel the
    task on shutdown, and handlers run on the same loop that owns Redis +
    WebSocket state, so cache.set / manager.broadcast don't deadlock.
    """
    try:
        await asyncio.to_thread(consumer.connect)
    except Exception as e:
        logger.error(f"Kafka consumer connect failed: {e}", exc_info=True)
        return

    try:
        while True:
            # poll returns dict[TopicPartition, list[ConsumerRecord]]; 200ms
            # poll is short enough to react to cancellation promptly.
            records = await asyncio.to_thread(consumer._consumer.poll, 200)
            if not records:
                continue
            for messages in records.values():
                for msg in messages:
                    handler = consumer._handlers.get(msg.topic)
                    if not handler:
                        continue
                    try:
                        if asyncio.iscoroutinefunction(handler):
                            await handler(msg.value)
                        else:
                            handler(msg.value)
                    except Exception as e:
                        logger.warning(
                            f"consumer handler error on {msg.topic}: {e}"
                        )
    except asyncio.CancelledError:
        logger.info("Kafka consumer loop cancelled — shutting down")
        raise
    except Exception as e:
        logger.error(f"Kafka consumer loop crashed: {e}", exc_info=True)
    finally:
        try:
            await asyncio.to_thread(consumer.disconnect)
        except Exception:
            pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")

    # Connect to Redis
    try:
        await cache.connect()
        logger.info("Connected to Redis")
    except Exception as e:
        logger.error(f"Failed to connect to Redis: {e}")

    # Connect to Kafka (no-op when KAFKA_ENABLED=false)
    try:
        kafka_producer.connect()
        if kafka_producer._producer:
            logger.info("Connected to Kafka")
    except Exception as e:
        logger.error(f"Failed to connect to Kafka: {e}")

    # Start Kafka consumer in background — fans out events to WebSocket
    # subscribers (live signal feed, news_signal, notifications, etc.).
    consumer_task = None
    if settings.KAFKA_ENABLED:
        try:
            from src.infrastructure.messaging.kafka_consumer import (
                EventHandlers,
                KafkaConsumerService,
            )

            consumer = KafkaConsumerService(
                topics=["market-updates", "stock-updates", "analysis-completed", "notifications"],
                group_id=f"{settings.KAFKA_GROUP_ID}-api",
            )
            consumer.register_handler("market-updates", EventHandlers.handle_market_update)
            consumer.register_handler("stock-updates", EventHandlers.handle_stock_update)
            consumer.register_handler("analysis-completed", EventHandlers.handle_analysis_completed)
            consumer.register_handler("notifications", EventHandlers.handle_notification)
            consumer_task = asyncio.create_task(_consume_kafka_loop(consumer))
            logger.info(
                "Kafka consumer task started for market-updates + stock-updates + analysis-completed + notifications"
            )
        except Exception as e:
            logger.warning(f"Failed to start Kafka consumer: {e}")

    yield

    # Shutdown
    logger.info(f"Shutting down {settings.APP_NAME}")
    if consumer_task is not None:
        consumer_task.cancel()
        try:
            await asyncio.wait_for(consumer_task, timeout=2)
        except (asyncio.CancelledError, asyncio.TimeoutError):
            pass
    from src.infrastructure.services.real_time_stock_service import real_time_stock_service

    real_time_stock_service.stop()
    await cache.disconnect()
    kafka_producer.disconnect()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered stock analysis backend with Clean Architecture",
    lifespan=lifespan,
)

# CORS middleware. `allow_origin_regex` covers the dynamic Vercel preview
# URLs (e.g. frontend-<hash>-khybort-9795s-projects.vercel.app) which can't
# be enumerated in CORS_ORIGINS.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=settings.CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# GZip compression middleware for better performance
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Add security headers via custom middleware
from starlette.middleware.base import BaseHTTPMiddleware

# Security headers middleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response = await call_next(request)
        # Add security headers
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        # Only add HSTS in production
        if not settings.DEBUG:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response


app.add_middleware(SecurityHeadersMiddleware)

# Prometheus metrics endpoint (LLM tokens, costs, latency — see
# infrastructure/observability/llm_metrics.py). Mounted at /metrics for
# Prometheus to scrape.
from prometheus_client import make_asgi_app

# Importing the metrics module registers the collectors at import-time.
from src.infrastructure.observability import llm_metrics  # noqa: F401

app.mount("/metrics", make_asgi_app())

# Include routers
app.include_router(api_router, prefix=settings.API_V1_PREFIX)

# Include GraphQL router
from src.presentation.graphql.schema import create_graphql_router

graphql_router = create_graphql_router()
app.include_router(graphql_router, prefix=settings.API_V1_PREFIX)

# Exception handlers
app.add_exception_handler(Exception, exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.get("/ready")
async def readiness_check():
    """Readiness check endpoint - checks all critical dependencies"""
    checks = {
        "database": False,
        "redis": False,
        "kafka": False,
    }
    errors = []

    # Check database
    try:
        from sqlalchemy import text

        from src.infrastructure.database.base import AsyncSessionLocal

        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        checks["database"] = True
    except Exception as e:
        errors.append(f"Database: {str(e)}")

    # Check Redis
    try:
        from src.infrastructure.cache.redis_cache import cache

        await cache.set("health_check", "ok", ttl=1)
        result = await cache.get("health_check")
        if result == "ok":
            checks["redis"] = True
    except Exception as e:
        errors.append(f"Redis: {str(e)}")

    # Check Kafka (producer connection)
    try:
        from src.infrastructure.messaging.kafka_producer import kafka_producer

        # Try to get metadata to verify connection
        if kafka_producer._producer:
            checks["kafka"] = True
    except Exception as e:
        errors.append(f"Kafka: {str(e)}")

    all_ready = all(checks.values())

    if all_ready:
        return {"status": "ready", "checks": checks}
    else:
        from fastapi import status
        from fastapi.responses import JSONResponse

        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "checks": checks, "errors": errors},
        )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )
