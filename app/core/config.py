import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database and cache URLs should also use container hosts, but keep env overrides
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "postgresql://resume_user:resume_pass@db:5432/resume_db"
    )
    REDIS_URL: str = os.getenv(
        "REDIS_URL",
        "redis://redis:6379/0"
    )

    # Kafka connection — use docker host by default, not localhost
    KAFKA_BOOTSTRAP_SERVERS: str = os.getenv(
        "KAFKA_BOOTSTRAP_SERVERS",
        "kafka:9092"
    )
    KAFKA_TOPIC: str = os.getenv("KAFKA_TOPIC", "job_ingestion")

settings = Settings()

# expose simple constants for other modules
KAFKA_BOOTSTRAP_SERVERS = settings.KAFKA_BOOTSTRAP_SERVERS
KAFKA_TOPIC = settings.KAFKA_TOPIC
