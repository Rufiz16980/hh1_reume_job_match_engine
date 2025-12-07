# app/schemas/job.py
from typing import List, Optional
from pydantic import BaseModel

class RankedJob(BaseModel):
    id: Optional[str] = None            # ← add this
    title: Optional[str] = ""
    company: Optional[str] = None
    url: Optional[str] = ""
    score: float
    explanation: dict
    matched_skills: Optional[List[str]] = None

class JobPage(BaseModel):
    page: int
    page_size: int
    total: int
    total_pages: int
    items: List[RankedJob]
