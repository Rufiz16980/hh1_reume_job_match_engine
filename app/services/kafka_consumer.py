from confluent_kafka import Consumer
import pyarrow.fs as fs
import json
import time
import sys

from app.db import crud, database
from app.utils.kafka_config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC, KAFKA_GROUP_ID
from app.utils.logging import get_logger
from app.utils.config import settings
from app.db.database import init_db

init_db()

log = get_logger(__name__)


def _normalize_job(payload):
    """
    Accepts hh.ru-style dict OR simple test dict OR JSON string.
    Returns a dict compatible with crud.insert_job (expects hh.ru-ish keys).
    """
    # If payload is a JSON string, try to parse once
    if isinstance(payload, str):
        try:
            payload = json.loads(payload)
        except Exception:
            # string that isn't JSON -> treat as title-only
            return {
                "id": None,
                "name": str(payload),
                "employer": {"name": None},
                "area": {"name": None},
                "salary": None,
                "alternate_url": None,
            }

    if not isinstance(payload, dict):
        # Not parsable -> safe defaults
        return {
            "id": None,
            "name": None,
            "employer": {"name": None},
            "area": {"name": None},
            "salary": None,
            "alternate_url": None,
        }

    # Case A: looks like hh.ru schema
    if "name" in payload or "employer" in payload or "alternate_url" in payload:
        return {
            "id": payload.get("id"),
            "name": payload.get("name"),
            "employer": payload.get("employer") or {"name": None},
            "area": payload.get("area") or {"name": None},
            "salary": payload.get("salary"),
            "alternate_url": payload.get("alternate_url"),
        }

    # Case B: simple test format {"job_id","title","company","area","salary","url"}
    if "job_id" in payload or "title" in payload or "company" in payload:
        return {
            "id": payload.get("job_id"),
            "name": payload.get("title"),
            "employer": {"name": payload.get("company")},
            "area": {"name": payload.get("area")},
            "salary": payload.get("salary"),
            "alternate_url": payload.get("url"),
        }

    # Unknown shape -> try to map best effort
    return {
        "id": payload.get("id"),
        "name": payload.get("name"),
        "employer": payload.get("employer") or {"name": None},
        "area": payload.get("area") or {"name": None},
        "salary": payload.get("salary"),
        "alternate_url": payload.get("alternate_url"),
    }


def write_to_hdfs(job, job_id):
    """Write JSON payload to HDFS using PyArrow filesystem."""
    hdfs, _ = fs.FileSystem.from_uri(settings.HDFS_NAMENODE)
    path = f"{settings.RAW_JOBS_DIR}/{job_id}.json"
    data = json.dumps(job, ensure_ascii=False, indent=2).encode("utf-8")
    with hdfs.open_output_stream(path) as f:
        f.write(data)
    return path


def consume_jobs():
    """Consume job messages from Kafka, insert into DB, and mirror to HDFS."""
    # --- Kafka Consumer setup ---
    consumer_conf = {
        "bootstrap.servers": KAFKA_BOOTSTRAP_SERVERS,
        "group.id": KAFKA_GROUP_ID,
        "auto.offset.reset": "earliest",
    }
    consumer = Consumer(consumer_conf)
    consumer.subscribe([KAFKA_TOPIC])
    log.info(f"📡 Listening on Kafka topic: {KAFKA_TOPIC}")

    # --- DB setup ---
    db = database.SessionLocal()

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                log.error(f"Kafka error: {msg.error()}")
                continue

            try:
                raw = msg.value().decode("utf-8")
                payload = json.loads(raw)
                job = _normalize_job(payload)
                job_id = str(job.get("id") or int(time.time() * 1000))

                # --- Phase 2: Insert into PostgreSQL ---
                try:
                    crud.insert_job(db, job)
                    log.info(f"Inserted job {job_id} into PostgreSQL.")
                except Exception as e:
                    log.error(f"❌ DB insert failed for job {job_id}: {e}")

                # --- Phase 3: Write to HDFS ---
                try:
                    hdfs_path = write_to_hdfs(job, job_id)
                    log.info(f"📁 Stored raw job {job_id} to HDFS at {hdfs_path}")
                except Exception as e:
                    log.error(f"❌ HDFS write failed for job {job_id}: {e}")

            except Exception as e:
                log.error(f"❌ Message processing failed: {e}")

    except KeyboardInterrupt:
        log.info("🛑 Consumer interrupted by user, closing...")
    finally:
        consumer.close()
        db.close()
        log.info("✅ Kafka consumer stopped cleanly.")


if __name__ == "__main__":
    try:
        consume_jobs()
    except Exception as e:
        log.error(f"Unhandled error: {e}")
        sys.exit(1)
