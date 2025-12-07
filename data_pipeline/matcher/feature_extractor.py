"""
feature_extractor.py
--------------------
Extracts measurable features between a candidate resume and a job listing.

Each feature is a numeric signal (0–1 or boolean) that reflects alignment.
These features will later be passed to the scoring module.

Feature examples:
- Skill overlap ratio
- Experience compatibility
- Location or remote match
- Keyword density (optional)
"""

import re
from typing import Dict, List
from nltk.corpus import stopwords
from .config import ENABLE_KEYWORD_DENSITY, ENABLE_REMOTE_BONUS
from .preprocessor import preprocess
from data_pipeline.searcher.schemas import ParsedResume, CanonicalJob


# Preload English stopwords (used for keyword density)
STOPWORDS = set(stopwords.words("english"))


# ───────────────────────────────────────────────────────────────
# 🧠 FEATURE 1: SKILL OVERLAP
# ───────────────────────────────────────────────────────────────

def compute_skill_overlap(resume_skills: List[str], job_text: str) -> float:
    """
    Computes ratio of resume skills that appear in job description.
    """
    if not resume_skills or not job_text:
        return 0.0

    job_tokens = preprocess(job_text)
    job_token_set = set(job_tokens)

    match_count = sum(1 for skill in resume_skills if skill.lower() in job_token_set)
    return match_count / len(resume_skills)


# ───────────────────────────────────────────────────────────────
# 🧠 FEATURE 2: EXPERIENCE MATCH
# ───────────────────────────────────────────────────────────────

def compute_experience_match(resume_exp: str, job_exp: str) -> int:
    """
    Compares years of experience between resume and job.
    - Returns 1 if candidate meets or exceeds job requirement, else 0.
    """
    if not job_exp:
        return 1  # if unspecified, assume suitable

    # Extract numeric years from text (e.g., "3 years", "1–3 years")
    def extract_years(s):
        matches = re.findall(r"\d+", s)
        return int(matches[0]) if matches else 0

    candidate_years = extract_years(resume_exp)
    job_years = extract_years(job_exp)
    return 1 if candidate_years >= job_years else 0


# ───────────────────────────────────────────────────────────────
# 🧠 FEATURE 3: LOCATION MATCH
# ───────────────────────────────────────────────────────────────

def compute_location_match(resume_address: str, job_location: str, job_desc: str = "") -> int:
    """
    +1 if job is remote or in same city as resume.
    """
    resume_address = (resume_address or "").lower()
    job_location = (job_location or "").lower()
    job_desc = (job_desc or "").lower()

    if "remote" in job_location or "home office" in job_desc:
        return 1
    if resume_address and job_location and any(city in job_location for city in resume_address.split()):
        return 1
    return 0


# ───────────────────────────────────────────────────────────────
# 🧠 FEATURE 4: KEYWORD DENSITY (optional)
# ───────────────────────────────────────────────────────────────

def compute_keyword_density(resume_skills: List[str], job_text: str) -> float:
    """
    Measures how densely resume skills appear in the job text.
    Returns: skill keyword hits / total tokens (normalized).
    """
    if not ENABLE_KEYWORD_DENSITY:
        return 0.0
    if not job_text:
        return 0.0

    tokens = preprocess(job_text)
    total = len(tokens)
    if total == 0:
        return 0.0

    hits = sum(1 for t in tokens if t in [s.lower() for s in resume_skills])
    return hits / total


# ───────────────────────────────────────────────────────────────
# 🧠 FEATURE 5: REMOTE BONUS (optional)
# ───────────────────────────────────────────────────────────────

def compute_remote_bonus(job_title: str, job_desc: str, job_schedule: str) -> float:
    """
    Returns 1.0 if the job explicitly supports remote work, else 0.0.
    The actual boost weight is applied later in scoring.py.
    """
    if not ENABLE_REMOTE_BONUS:
        return 0.0

    combined_text = f"{job_title or ''} {job_desc or ''} {job_schedule or ''}".lower()
    remote_indicators = ["remote", "home office", "work from home", "telecommute", "hybrid"]

    return 1.0 if any(term in combined_text for term in remote_indicators) else 0.0



# ───────────────────────────────────────────────────────────────
# 🧩 MAIN WRAPPER
# ───────────────────────────────────────────────────────────────

def extract_features(resume: ParsedResume, job: CanonicalJob) -> Dict[str, float]:
    """
    Extracts all relevant feature scores between resume and job listing.
    """
    resume_skills = [s.skill.lower() for s in resume.technical_skills]
    resume_exp = resume.work_experience
    resume_address = resume.basic_info.address or ""

    job_text = f"{job.title} {job.description or ''} {job.requirements or ''}"
    job_exp = job.experience
    job_loc = job.location or ""
    job_sched = job.schedule or ""

    features = {
        "skill_overlap": compute_skill_overlap(resume_skills, job_text),
        "experience_match": compute_experience_match(resume_exp, job_exp),
        "location_match": compute_location_match(resume_address, job_loc, job.description),
        "keyword_density": compute_keyword_density(resume_skills, job_text),
        "remote_bonus": compute_remote_bonus(job.title, job.description, job_sched),
    }

    return features
