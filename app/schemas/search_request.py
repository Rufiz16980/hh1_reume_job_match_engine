# app/schemas/search_request.py
from typing import Optional
from pydantic import BaseModel
from .resume import ParsedResume


class SearchFilters(BaseModel):
    remote_preferred: bool = True
    location_hint: Optional[str] = None  # e.g., "Baku" (optional)
    top_k: int = 100                     # how many to keep overall
    page: int = 1                        # 1-based
    page_size: int = 100                  # items per page


class SearchAndMatchRequest(BaseModel):
    """
    Input for /jobs/search_and_match

    You can provide one of:
      - resume_id ........ fetch from DB or local uploads
      - resume_path ...... absolute or relative path to resume file
      - parsed_resume .... direct parsed JSON
      - parsed_resume_path path to parsed resume JSON file
    """
    resume_id: Optional[str] = None
    resume_path: Optional[str] = None
    parsed_resume: Optional[ParsedResume] = None
    parsed_resume_path: Optional[str] = None
    filters: SearchFilters = SearchFilters()
    query: Optional[str] = None
