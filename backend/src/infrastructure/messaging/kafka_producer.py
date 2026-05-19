"""Kafka producer"""
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional

from kafka import KafkaProducer
from kafka.errors import KafkaError

from src.config import settings

logger = logging.getLogger(__name__)


def json_serializer(obj):
    """JSON serializer that handles datetime objects"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


class KafkaProducerService:
    """Kafka producer service"""

    def __init__(self):
        self._producer: Optional[KafkaProducer] = None
        self._enabled: bool = getattr(settings, "KAFKA_ENABLED", True)

    def connect(self):
        """Connect to Kafka. No-op when KAFKA_ENABLED is false."""
        if not self._enabled:
            logger.info("Kafka disabled (KAFKA_ENABLED=false); skipping connect")
            return
        if not self._producer:
            self._producer = KafkaProducer(
                bootstrap_servers=settings.KAFKA_BOOTSTRAP_SERVERS.split(","),
                value_serializer=lambda v: json.dumps(v, default=json_serializer).encode("utf-8"),
                key_serializer=lambda k: k.encode("utf-8") if k else None,
                acks="all",
                retries=3,
                max_in_flight_requests_per_connection=1,
            )

    def disconnect(self):
        """Disconnect from Kafka"""
        if self._producer:
            self._producer.close()
            self._producer = None

    def publish(
        self,
        topic: str,
        message: Dict[str, Any],
        key: Optional[str] = None,
    ) -> bool:
        """Publish message to topic. Returns False silently when Kafka is disabled."""
        if not self._enabled:
            return False
        if not self._producer:
            self.connect()
        if not self._producer:
            return False

        try:
            future = self._producer.send(topic, value=message, key=key)
            # Wait for message to be sent
            record_metadata = future.get(timeout=10)
            logger.info(
                f"Message published to topic {record_metadata.topic} "
                f"partition {record_metadata.partition} "
                f"offset {record_metadata.offset}"
            )
            return True
        except KafkaError as e:
            logger.error(f"Failed to publish message: {e}")
            return False

    def publish_stock_update(self, symbol: str, price_data: Dict[str, Any]):
        """Publish stock update event"""
        return self.publish(
            topic="stock-updates",
            message={
                "symbol": symbol,
                "price_data": price_data,
                "timestamp": price_data.get("timestamp"),
            },
            key=symbol,
        )

    def publish_analysis_completed(
        self,
        analysis_id: int,
        stock_id: int,
        user_id: int,
        result: Dict[str, Any],
    ):
        """Publish analysis completion event"""
        return self.publish(
            topic="analysis-completed",
            message={
                "analysis_id": analysis_id,
                "stock_id": stock_id,
                "user_id": user_id,
                "result": result,
            },
            key=str(analysis_id),
        )

    def publish_schedule_trigger(self, schedule_id: int, stock_id: int):
        """Publish schedule trigger event"""
        return self.publish(
            topic="schedule-triggers",
            message={
                "schedule_id": schedule_id,
                "stock_id": stock_id,
            },
            key=str(schedule_id),
        )

    def publish_notification(self, user_id: int, notification_type: str, message: str):
        """Publish notification event"""
        return self.publish(
            topic="notifications",
            message={
                "user_id": user_id,
                "type": notification_type,
                "message": message,
            },
            key=str(user_id),
        )

    def publish_market_update(self, payload: Dict[str, Any]):
        """Publish a generic market-update event.

        Called by signal/scan tasks (daily summary, watchdog alerts, news
        signal, etc.). Consumers fan out to dashboards/WebSocket.
        """
        msg = dict(payload)
        msg.setdefault("timestamp", datetime.utcnow().isoformat())
        return self.publish(topic="market-updates", message=msg)

    def publish_signal_generated(self, symbol: str, signal: Dict[str, Any]):
        """Publish a newly-generated trading signal to the market-updates topic.

        Dashboards subscribed via WebSocket invalidate their `signals` query
        on receipt of the event.
        """
        return self.publish_market_update(
            {
                "type": "signal_generated",
                "symbol": symbol,
                **signal,
            }
        )


# Global producer instance
kafka_producer = KafkaProducerService()
