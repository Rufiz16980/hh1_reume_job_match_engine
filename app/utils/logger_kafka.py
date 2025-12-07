import os, json
from datetime import datetime
from app.models.event_schema import EventSchema
from app.services.kafka_producer import kafka_producer
from app.utils.logging import get_logger
from app.utils.config import settings

log = get_logger(__name__)

# Path for local fallback log (JSON Lines format)
FALLBACK_LOG_PATH = os.path.join(settings.DATA_DIR, "kafka_fallback.jsonl")
os.makedirs(os.path.dirname(FALLBACK_LOG_PATH), exist_ok=True)

def log_event(event_type: str, entity_id: str | None = None, user_id: str | None = None, metadata: dict | None = None):
    """
    Unified event logger — records both locally (FastAPI log) and sends to Kafka.
    If Kafka is offline, it automatically switches to JSON fallback logging.
    """
    try:
        event = EventSchema(
            event_type=event_type,
            entity_id=entity_id,
            user_id=user_id,
            metadata=metadata or {},
            source="backend",
        )

        # 🟢 Step 1: Always print to terminal
        log.info(f"[EVENT] {event.event_type} | entity={entity_id} | user={user_id}")

        # 🟡 Step 2: Try sending to Kafka
        try:
            kafka_producer.send_event(event)
            log.info("[KAFKA] ✅ Event sent successfully.")
        except Exception as e:
            # 🔴 Step 3: Fallback if Kafka is unavailable
            log.warning(f"[KAFKA] ⚠️ Kafka unavailable, activating fallback ({e})")
            with open(FALLBACK_LOG_PATH, "a", encoding="utf-8") as f:
                record = {
                    "timestamp": datetime.utcnow().isoformat(),
                    **event.dict(),
                    "fallback": True
                }
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
            log.info(f"[FALLBACK] ✅ Event appended to local log: {FALLBACK_LOG_PATH}")

        return event

    except Exception as e:
        log.warning(f"[EVENT_LOGGER] ❌ Failed to record event '{event_type}': {e}")
        return None
