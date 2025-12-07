import os

KAFKA_BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "kafka:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "job_ingestion")
KAFKA_GROUP_ID = os.getenv("KAFKA_GROUP_ID", "resume_matcher_consumer")
