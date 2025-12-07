from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import uuid


class EventSchema(BaseModel):
    """Represents a single event emitted to Kafka or local JSON logs."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()), description="Unique event ID")
    event_type: str = Field(..., description="Type of event (e.g., 'resume_uploaded', 'search_performed', 'job_saved')")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event creation timestamp (UTC)")
    user_id: Optional[str] = Field(default=None, description="Optional user ID or session ID")
    entity_id: Optional[str] = Field(default=None, description="ID of related object (e.g. job_id, resume_id)")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Extra event data (search filters, score, etc.)")
    source: str = Field(default="backend", description="Origin of event (e.g. 'backend', 'frontend', 'system')")

    class Config:
        json_schema_extra = {
            "example": {
                "event_type": "job_saved",
                "user_id": "12345",
                "entity_id": "job_9876",
                "metadata": {"job_title": "Data Analyst", "company": "Google"},
                "source": "backend"
            }
        }
