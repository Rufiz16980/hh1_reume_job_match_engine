import os
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    # 🔹 General
    APP_NAME: str = "ResumeMatcher"
    DEBUG: bool = False 
    DEFAULT_LIMIT_PER_QUERY: int = 5

    # 🔹 Database / Cache
    DATABASE_URL: str = Field(..., description="postgresql+psycopg2://user:pass@host:port/db")
    REDIS_URL: str = "redis://localhost:6379/0"

    # 🔹 Auth / JWT
    JWT_SECRET: str = Field(..., min_length=16)
    JWT_ALG: str = "HS256"
    JWT_EXPIRE_MIN: int = 60

    # 🔹 HeadHunter API
    HH_BASE_URL: str = "https://api.hh.ru/vacancies"
    HH_DEFAULT_AREA: int = 160  # Baku or configurable

    # 🔹 File scanning
    CLAMAV_ENABLED: bool = False
    MAX_UPLOAD_MB: int = 10
    ALLOWED_EXTS: tuple[str, ...] = (".pdf", ".docx", ".png", ".jpg", ".jpeg")

    # 🔹 Kafka (Phase 2)
    KAFKA_BOOTSTRAP_SERVERS: str = Field(..., description="Kafka broker, e.g. host.docker.internal:9092")
    KAFKA_TOPIC: str = Field(..., description="Kafka topic name for job ingestion")
    KAFKA_GROUP_ID: str = Field("resume_group", description="Kafka consumer group ID")

    # 🔹 Phase 3: HDFS / Spark configuration
    HDFS_NAMENODE: str = Field("hdfs://namenode:9000", description="HDFS Namenode URI")
    WEBHDFS_URL: str = Field("http://localhost:9870", description="WebHDFS endpoint for client access")
    HDFS_BASE: str = Field("/resume_matcher", description="Base directory for project data on HDFS")
    RAW_JOBS_DIR: str = Field("/resume_matcher/raw_jobs", description="Path for raw job JSONs")
    NORMALIZED_DIR: str = Field("/resume_matcher/normalized", description="Path for normalized outputs")

    # ✅ Spark connection field
    SPARK_MASTER_URL: str = Field("spark://spark-master:7077", description="Spark master URL")

    # ✅ Toggle heavy parser
    USE_HEAVY_RESUME_PARSER: bool = bool(int(os.getenv("USE_HEAVY_RESUME_PARSER", "1")))

    # ✅ Base local data directory
    DATA_DIR: str = Field(
        default=os.getenv("DATA_DIR", r"F:\Projects\resume_matcher\data_pipeline\data"),
        description="Local data root for uploads/parsed_json when DB is offline"
    )

    # ✅ Local subdirectories
    UPLOADS_DIR: str = Field(
        default=os.path.join(os.getenv("DATA_DIR", r"F:\Projects\resume_matcher\data_pipeline\data"), "uploads"),
        description="Where raw uploaded resumes are stored"
    )
    PARSED_DIR: str = Field(
        default=os.path.join(os.getenv("DATA_DIR", r"F:\Projects\resume_matcher\data_pipeline\data"), "parsed_json"),
        description="Where parsed resume JSON files are stored"
    )

    # ✅ NEW: Directories used by resource_manager
    SEARCH_RESULTS_DIR: str = Field(
        default=os.path.join(os.getenv("DATA_DIR", r"F:\Projects\resume_matcher\data_pipeline"), "searcher"),
        description="Directory where search results (results_search.json, cache) are stored"
    )
    MATCH_RESULTS_DIR: str = Field(
        default=os.path.join(os.getenv("DATA_DIR", r"F:\Projects\resume_matcher\data_pipeline"), "matcher"),
        description="Directory where temporary match results (results_ranked.json) are stored"
    )

    # ✅ Optional: For future session/user-scoped logging
    SESSION_LOG_DIR: str = Field(
        default=os.path.join(os.getenv("DATA_DIR", r"F:\Projects\resume_matcher"), "sessions"),
        description="Where session-based cleanup logs or temporary states can be stored"
    )

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


# Instantiate settings globally
settings = Settings()

# Ensure directories exist at startup
os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
os.makedirs(settings.PARSED_DIR, exist_ok=True)
os.makedirs(settings.SEARCH_RESULTS_DIR, exist_ok=True)
os.makedirs(settings.MATCH_RESULTS_DIR, exist_ok=True)
os.makedirs(settings.SESSION_LOG_DIR, exist_ok=True)
