"""
query_generator.py
------------------
Generates optimized HH.ru search queries based on parsed resume data.

Responsibilities:
- Load skill → synonym mapping from skills.json
- Select top-N skills (by count) from ParsedResume
- Expand queries with synonyms
- Optionally add location or role suffixes (later if needed)
- Return a list of unique, human-readable queries
"""

import os
import json
from typing import List, Dict
from nltk.corpus import stopwords
import nltk
from .schemas import ParsedResume
from .config import TOP_N_SKILLS

# Ensure NLTK stopwords are available
nltk.download("stopwords", quiet=True)
STOPWORDS = set(stopwords.words("english"))


# ───────────────────────────────────────────────────────────────
# 📥 LOAD SYNONYMS
# ───────────────────────────────────────────────────────────────

def load_skill_synonyms() -> Dict[str, List[str]]:
    """
    Loads skill-synonym mapping from skills.json.
    Expected structure:
      [
        {"skill": "machine learning", "synonyms": ["ml", "deep learning", "ai modeling"]},
        {"skill": "python", "synonyms": ["django", "flask", "pandas"]}
      ]
    """
    path = os.path.join(
        os.path.dirname(__file__),
        "..", "pdf_parser2", "skills_parser", "skills.json"
    )

    if not os.path.exists(path):
        raise FileNotFoundError(f"skills.json not found at: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Convert to lowercase dict for quick lookup
    synonyms_map = {entry["skill"].lower(): entry.get("synonyms", []) for entry in data}
    return synonyms_map


# ───────────────────────────────────────────────────────────────
# 🔍 QUERY GENERATION LOGIC
# ───────────────────────────────────────────────────────────────

def generate_search_queries(parsed_resume: ParsedResume, top_n: int = TOP_N_SKILLS) -> List[str]:
    """
    Generates list of keyword-based search queries for HH.ru
    using top technical skills and synonyms.

    Args:
        parsed_resume (ParsedResume): Parsed resume data structure.
        top_n (int): Number of top skills to consider.

    Returns:
        List[str]: Deduplicated list of candidate queries.
    """
    synonyms_map = load_skill_synonyms()
    queries = set()

    # Get top skills from parsed resume
    skills_sorted = sorted(
        parsed_resume.technical_skills,
        key=lambda s: s.count,
        reverse=True
    )[:top_n]

    for skill_obj in skills_sorted:
        skill = skill_obj.skill.lower().strip()

        # Skip noisy or irrelevant tokens
        if skill in STOPWORDS or len(skill) <= 2:
            continue

        base_terms = [skill]

        # Expand with synonyms if available
        if skill in synonyms_map:
            base_terms.extend(synonyms_map[skill])

        # Clean up duplicates and join into single string
        unique_terms = list(dict.fromkeys(base_terms))  # preserve order
        query_text = " ".join(unique_terms)
        queries.add(query_text)

    # If no skills found, fallback to a general search
    if not queries:
        queries.add("junior software developer remote")

    return list(queries)
