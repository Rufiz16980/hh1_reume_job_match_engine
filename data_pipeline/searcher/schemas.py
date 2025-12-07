from typing import List, Dict, Optional
from dataclasses import dataclass

@dataclass
class TechnicalSkill:
    skill: str
    count: int

@dataclass
class BasicInfo:
    name: str
    email: str
    phone: Optional[str]
    linkedin: Optional[str]
    github: Optional[str]
    address: Optional[str]
    additional_links: Optional[List[str]]

@dataclass
class EducationEntry:
    description: str
    degree: List[str]
    major: List[str]
    date: List[str]
    university: List[str]
    location: List[str]

@dataclass
class ParsedResume:
    """Represents a parsed resume JSON produced by pdf_parser."""
    basic_info: BasicInfo
    education: List[EducationEntry]
    work_experience: str
    technical_skills: List[TechnicalSkill]
    # we ignore soft_skills for now

@dataclass
class RawHHItem:
    id: str
    name: str
    alternate_url: str
    employer: Optional[Dict]
    salary: Optional[Dict]
    experience: Optional[Dict]
    schedule: Optional[Dict]
    employment: Optional[Dict]
    area: Optional[Dict]
    snippet: Optional[Dict]
    description: Optional[str]

@dataclass
class CanonicalJob:
    """Normalized job listing ready for processing and matching."""
    id: str
    title: str
    company: Optional[str]
    url: str
    salary: Optional[str]
    experience: Optional[str]
    employment: Optional[str]
    schedule: Optional[str]
    location: Optional[str]
    description: Optional[str]
    requirements: Optional[str]
    source_query: Optional[str]  # which search query produced it

@dataclass
class SearchOutput:
    """Final result of the searcher pipeline."""
    queries: List[str]
    jobs: List[CanonicalJob]

