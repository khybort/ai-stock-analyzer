"""Main FastAPI application"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.config import settings
from src.presentation.api import router as api_router
from src.infrastructure.cache.redis_cache import cache
from src.infrastructure.messaging.kafka_producer import kafka_producer
from src.presentation.middleware.error_handler import (
    exception_handler,
    http_exception_handler,
    validation_exception_handler,
)
from src.infrastructure.logging_config import setup_logging
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
import asyncio

# Setup logging
logger = setup_logging()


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
    
    # Connect to Kafka
    try:
        kafka_producer.connect()
        logger.info("Connected to Kafka")
    except Exception as e:
        logger.error(f"Failed to connect to Kafka: {e}")
    
    # Start Kafka consumer in background (optional)
    # from src.infrastructure.messaging.kafka_consumer import KafkaConsumerService, EventHandlers
    # consumer = KafkaConsumerService(
    #     topics=["stock-updates", "analysis-completed", "schedule-triggers", "notifications"]
    # )
    # consumer.register_handler("stock-updates", EventHandlers.handle_stock_update)
    # consumer.register_handler("analysis-completed", EventHandlers.handle_analysis_completed)
    # consumer.register_handler("schedule-triggers", EventHandlers.handle_schedule_trigger)
    # consumer.register_handler("notifications", EventHandlers.handle_notification)
    # asyncio.create_task(consumer.start_consuming())
    
    yield
    
    # Shutdown
    logger.info(f"Shutting down {settings.APP_NAME}")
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

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    """Readiness check endpoint"""
    # TODO: Check database, redis, kafka connections
    return {"status": "ready"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
    )

