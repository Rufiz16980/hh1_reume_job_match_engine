# app/schemas/resume.py
from typing import List, Optional
from pydantic import BaseModel, Field


class TechnicalSkill(BaseModel):
    skill: str
    count: Optional[int] = 0


class BasicInfo(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    address: Optional[str] = None
    additional_links: Optional[List[str]] = None


class EducationEntry(BaseModel):
    description: Optional[str] = None
    degree: List[str] = Field(default_factory=list)
    major: List[str] = Field(default_factory=list)
    date: List[str] = Field(default_factory=list)
    university: List[str] = Field(default_factory=list)
    location: List[str] = Field(default_factory=list)


class ParsedResume(BaseModel):
    """API-facing version of your parsed resume structure."""
    basic_info: BasicInfo
    education: List[EducationEntry] = Field(default_factory=list)
    work_experience: str = "0"
    technical_skills: List[TechnicalSkill] = Field(default_factory=list)
    # ignoring soft skills for now

# ----------------- API Response Wrapper -----------------
class ParsedResumeResponse(BaseModel):
    """Full API response for /resume/parse endpoint."""
    status: str
    meta: dict
    parsed_resume: ParsedResume
    paths: Optional[dict] = None
