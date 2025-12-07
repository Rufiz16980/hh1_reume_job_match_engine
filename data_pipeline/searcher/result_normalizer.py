"""
normalizer.py
--------------
Converts raw HH.ru API responses (RawHHItem) into unified CanonicalJob objects.
Performs:
- Field extraction (title, company, salary, etc.)
- HTML cleaning
- Optional translation to English
- Requirements text assembly

This layer keeps searcher output consistent for matcher or later modules.
"""

from typing import Dict, Optional
from .schemas import CanonicalJob, RawHHItem
import asyncio
from .translation_utils import clean_html, translate_to_english, translate_batch_async



# ───────────────────────────────────────────────────────────────
# 🧮 SALARY HANDLING
# ───────────────────────────────────────────────────────────────

def _format_salary(salary_data: Optional[Dict]) -> str:
    """Formats HH salary dict into a human-readable string."""
    if not salary_data:
        return "Not specified"

    sal_from = salary_data.get("from")
    sal_to = salary_data.get("to")
    currency = salary_data.get("currency", "")

    if sal_from and sal_to:
        return f"{sal_from} - {sal_to} {currency}"
    elif sal_from:
        return f"From {sal_from} {currency}"
    elif sal_to:
        return f"Up to {sal_to} {currency}"
    return "Not specified"


# ───────────────────────────────────────────────────────────────
# 📋 REQUIREMENTS ASSEMBLY
# ───────────────────────────────────────────────────────────────

def _combine_requirements(vacancy_data: Dict) -> str:
    """Collects requirement-related info into one text block for translation."""
    parts = []
    exp = vacancy_data.get("experience", {})
    emp = vacancy_data.get("employment", {})
    sched = vacancy_data.get("schedule", {})
    skills = [s.get("name", "") for s in vacancy_data.get("key_skills", []) if s.get("name")]
    langs = []
    for lang in vacancy_data.get("languages", []):
        lang_name = lang.get("name", "")
        level_name = lang.get("level", {}).get("name", "")
        langs.append(f"{lang_name} ({level_name})")

    if exp: parts.append(f"Experience: {exp.get('name', '')}")
    if emp: parts.append(f"Employment: {emp.get('name', '')}")
    if sched: parts.append(f"Schedule: {sched.get('name', '')}")
    if skills: parts.append("Key Skills: " + ", ".join(skills))
    if langs: parts.append("Languages: " + ", ".join(langs))

    return "\n   ".join(parts) if parts else "No specific requirements listed."

# ───────────────────────────────────────────────────────────────
# 🧩 MAIN NORMALIZATION FUNCTION
# ───────────────────────────────────────────────────────────────

async def normalize_job(vacancy_data: Dict, source_query: str) -> CanonicalJob:
    texts_to_translate = {
        "title": vacancy_data.get("name", "No title"),
        "experience": vacancy_data.get("experience", {}).get("name", "Not specified"),
        "employment": vacancy_data.get("employment", {}).get("name", "Not specified"),
        "schedule": vacancy_data.get("schedule", {}).get("name", "Not specified"),
        "description": clean_html(vacancy_data.get("description", "")),
        "requirements": _combine_requirements(vacancy_data),
    }

    translated_values = await translate_batch_async(list(texts_to_translate.values()))
    translated = dict(zip(texts_to_translate.keys(), translated_values))

    job = CanonicalJob(
        id=str(vacancy_data.get("id", "")),
        title=translated["title"],
        company=vacancy_data.get("employer", {}).get("name"),
        url=vacancy_data.get("alternate_url", ""),
        salary=_format_salary(vacancy_data.get("salary")),
        experience=translated["experience"],
        employment=translated["employment"],
        schedule=translated["schedule"],
        location=vacancy_data.get("area", {}).get("name", "Remote or Not specified"),
        description=translated["description"],
        requirements=translated["requirements"],
        source_query=source_query,
    )
    return job

