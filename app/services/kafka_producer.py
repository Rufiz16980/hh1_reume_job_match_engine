import json
import asyncio
from datetime import datetime
from confluent_kafka import Producer
from app.utils.config import settings
from app.models.event_schema import EventSchema
from app.utils.logging import get_logger

log = get_logger(__name__)


class KafkaProducerService:
    """Reusable singleton Kafka producer for emitting structured events."""

    _instance = None

    def __init__(self):
        if KafkaProducerService._instance is not None:
            raise RuntimeError("KafkaProducerService is a singleton — use get_instance()")
        try:
            conf = {
                "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
                "client.id": settings.APP_NAME,
            }
            self._producer = Producer(conf)
            self._enabled = True
            log.info(f"[KAFKA_PRODUCER] ✅ Connected to {settings.KAFKA_BOOTSTRAP_SERVERS}")
        except Exception as e:
            log.warning(f"[KAFKA_PRODUCER] ⚠️ Kafka unavailable ({e}); fallback to console only.")
            self._producer = None
            self._enabled = False

    @classmethod
    def get_instance(cls):
        if cls._instance is None:
            cls._instance = KafkaProducerService()
        return cls._instance

    def _delivery_report(self, err, msg):
        """Callback triggered when Kafka acknowledges message delivery."""
        if err is not None:
            log.warning(f"[KAFKA_PRODUCER] ❌ Delivery failed: {err}")
        else:
            log.debug(f"[KAFKA_PRODUCER] 📬 Delivered to {msg.topic()} [{msg.partition()}]")

    def send_event(self, event: EventSchema, topic: str | None = None):
        """Send structured event to Kafka or fallback."""
        topic = topic or settings.KAFKA_TOPIC or "user_events"

        try:
            payload = event.model_dump_json()
            if self._enabled and self._producer:
                self._producer.produce(topic, value=payload.encode("utf-8"), callback=self._delivery_report)
                self._producer.poll(0)
                log.info(f"[KAFKA_PRODUCER] 📤 Sent event: {event.event_type} ({event.entity_id or 'no-id'})")
            else:
                # Fallback: log to console
                log.info(f"[KAFKA_FALLBACK] {payload}")
        except Exception as e:
            log.error(f"[KAFKA_PRODUCER] ❌ Failed to send event {event.event_type}: {e}")

    def flush(self):
        """Ensure all pending messages are delivered before shutdown."""
        if self._enabled and self._producer:
            try:
                self._producer.flush()
            except Exception:
                pass


# ✅ Global instance (import and reuse)
kafka_producer = KafkaProducerService.get_instance()
