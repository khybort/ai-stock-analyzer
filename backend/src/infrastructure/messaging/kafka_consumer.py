"""Kafka consumer"""
import asyncio
import json
import logging
from typing import Any, Callable, Dict, Optional

from kafka import KafkaConsumer
from kafka.errors import KafkaError

from src.config import settings

logger = logging.getLogger(__name__)


class KafkaConsumerService:
    """Kafka consumer service"""

    def __init__(self, topics: list[str], group_id: Optional[str] = None):
        self.topics = topics
        self.group_id = group_id or settings.KAFKA_GROUP_ID
        self._consumer: Optional[KafkaConsumer] = None
        self._handlers: Dict[str, Callable] = {}

    def connect(self):
        """Connect to Kafka"""
        if not self._consumer:
            self._consumer = KafkaConsumer(
                *self.topics,
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(","),
                group_id=self.group_id,
                value_deserializer=lambda m: json.loads(m.decode("utf-8")),
                key_deserializer=lambda k: k.decode("utf-8") if k else None,
                # Dashboards care about live events, not historical backlogs.
                # New consumer groups start at HEAD so a backend restart does
                # not flood Redis/WS with hours of old market events.
                auto_offset_reset="latest",
                enable_auto_commit=True,
            )

    def disconnect(self):
        """Disconnect from Kafka"""
        if self._consumer:
            self._consumer.close()
            self._consumer = None

    def register_handler(self, topic: str, handler: Callable[[Dict[str, Any]], None]):
        """Register handler for topic"""
        self._handlers[topic] = handler

    async def start_consuming(self):
        """Start consuming messages"""
        if not self._consumer:
            self.connect()

        logger.info(f"Starting consumer for topics: {self.topics}")

        try:
            for message in self._consumer:
                topic = message.topic
                value = message.value
                key = message.key

                logger.info(f"Received message from topic {topic}, key: {key}")

                if topic in self._handlers:
                    handler = self._handlers[topic]
                    try:
                        # Run handler in async context
                        if asyncio.iscoroutinefunction(handler):
                            await handler(value)
                        else:
                            handler(value)
                    except Exception as e:
                        logger.error(f"Error processing message from {topic}: {e}")
                else:
                    logger.warning(f"No handler registered for topic {topic}")

        except KafkaError as e:
            logger.error(f"Kafka consumer error: {e}")
        finally:
            self.disconnect()


class EventHandlers:
    """Event handlers for Kafka messages"""

    @staticmethod
    async def handle_stock_update(message: Dict[str, Any]):
        """Handle stock update event"""
        from src.infrastructure.cache.redis_cache import cache
        from src.presentation.websocket.manager import manager

        symbol = message.get("symbol")
        price_data = message.get("price_data")
        logger.info(f"Stock update for {symbol}: {price_data}")

        # Update cache
        cache_key = f"stock:{symbol}:price"
        await cache.set(cache_key, price_data, ttl=60)

        # Notify WebSocket clients
        await manager.send_stock_update(symbol, price_data)

    @staticmethod
    async def handle_analysis_completed(message: Dict[str, Any]):
        """Handle analysis completion event"""
        from src.domain.services.recommendation_service import RecommendationService
        from src.infrastructure.database.base import AsyncSessionLocal
        from src.infrastructure.database.repositories.analysis_repository import AnalysisRepository
        from src.infrastructure.database.repositories.recommendation_repository import (
            RecommendationRepository,
        )
        from src.infrastructure.database.repositories.stock_repository import StockRepository
        from src.infrastructure.services.recommendation_engine import RecommendationEngine
        from src.presentation.websocket.manager import manager

        analysis_id = message.get("analysis_id")
        user_id = message.get("user_id")
        result = message.get("result", {})

        logger.info(f"Analysis {analysis_id} completed for user {user_id}")

        async with AsyncSessionLocal() as session:
            analysis_repo = AnalysisRepository(session)
            recommendation_repo = RecommendationRepository(session)
            stock_repo = StockRepository(session)
            recommendation_service = RecommendationService()

            # Get analysis
            analysis = await analysis_repo.get_by_id(analysis_id)
            if not analysis:
                return

            # Generate recommendation
            from src.infrastructure.services.recommendation_engine import RecommendationEngine

            engine = RecommendationEngine(
                recommendation_repository=recommendation_repo,
                stock_repository=stock_repo,
                recommendation_service=recommendation_service,
            )

            try:
                recommendation = await engine.generate_from_analysis(analysis, user_id=user_id)
                if recommendation:
                    logger.info(
                        f"Generated recommendation {recommendation.id} for stock {analysis.stock_id} with technical analysis and risk profile"
                    )
            except Exception as e:
                logger.error(f"Error generating recommendation: {e}", exc_info=True)

            # Notify user via WebSocket
            await manager.send_analysis_complete(
                user_id=user_id,
                analysis_id=analysis_id,
                result=result,
            )

    @staticmethod
    async def handle_schedule_trigger(message: Dict[str, Any]):
        """Handle schedule trigger event"""
        from src.infrastructure.scheduler.celery_app import celery_app

        schedule_id = message.get("schedule_id")
        stock_id = message.get("stock_id")
        logger.info(f"Schedule {schedule_id} triggered for stock {stock_id}")

        # Trigger analysis task
        # Get schedule details from database
        from src.infrastructure.database.base import AsyncSessionLocal
        from src.infrastructure.database.repositories.schedule_repository import ScheduleRepository

        async with AsyncSessionLocal() as session:
            schedule_repo = ScheduleRepository(session)
            schedule = await schedule_repo.get_by_id(schedule_id)

            if schedule:
                # Execute analysis task
                celery_app.send_task(
                    "process_analysis",
                    args=[
                        None,  # analysis_id will be created
                        schedule.stock_id,
                        schedule.user_id,
                        schedule.analysis_type,
                        "",  # prompt
                    ],
                )

    @staticmethod
    async def handle_market_update(message: Dict[str, Any]):
        """Handle market-update events (signal_generated, news_signal, etc.).

        Broadcasts the event to all connected WebSocket dashboards so they
        can refresh their feeds without polling delay.
        """
        from src.presentation.websocket.manager import manager

        event_type = message.get("type") or "market_update"
        logger.info(f"Market update event: {event_type} for {message.get('symbol', '?')}")
        await manager.broadcast(
            {
                "event": event_type,
                "data": message,
            }
        )

    @staticmethod
    async def handle_notification(message: Dict[str, Any]):
        """Handle notification event"""
        from src.presentation.websocket.manager import manager

        user_id = message.get("user_id")
        notification_type = message.get("type")
        notification_message = message.get("message")
        logger.info(f"Notification for user {user_id}: {notification_message}")

        # Send via WebSocket
        await manager.send_notification(
            user_id=user_id,
            notification_type=notification_type,
            message=notification_message,
        )
