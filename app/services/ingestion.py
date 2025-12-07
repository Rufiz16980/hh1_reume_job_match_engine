import json
import asyncio
from kafka import KafkaProducer
from app.services.hh_api import search_jobs
from app.core.config import KAFKA_BOOTSTRAP_SERVERS, KAFKA_TOPIC

def ingest_jobs(keyword: str) -> int:
    producer = KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
    )
    jobs = asyncio.run(search_jobs(keyword, 160, 20, 0))
    for job in jobs:
        producer.send(KAFKA_TOPIC, job)
    producer.flush()
    producer.close()
    return len(jobs)
