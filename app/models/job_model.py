from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime


class JobModel(BaseModel):
    """Represents a single job record saved by a user."""
    job_id: str = Field(..., description="Unique job ID (from source or generated)")
    title: str = Field(..., description="Job title")
    company: Optional[str] = Field(default=None, description="Employer name")
    location: Optional[str] = Field(default=None, description="Job location or area")
    url: Optional[str] = Field(default=None, description="Direct job link")
    salary: Optional[str] = Field(default=None, description="Salary text or range")
    match_score: Optional[float] = Field(default=None, description="Matching or ranking score (0–1)")
    saved_at: datetime = Field(default_factory=datetime.utcnow, description="When the job was saved")
    notes: Optional[str] = Field(default=None, description="Optional user notes or tags")

    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "123456",
                "title": "Backend Developer",
                "company": "Microsoft",
                "location": "Baku",
                "url": "https://hh.ru/vacancy/123456",
                "salary": "150,000 ₽",
                "match_score": 0.92,
                "notes": "Looks interesting"
            }
        }
