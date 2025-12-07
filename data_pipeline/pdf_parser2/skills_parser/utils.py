import io
import os
import pandas as pd
from pdfminer.high_level import extract_text as pdf_extract_text

def extract_text(file_path):
    """Extract plain text from a PDF (single file version)."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(file_path)
    return pdf_extract_text(file_path)

def extract_skills(nlp_doc, noun_chunks, skills_file):
    """
    Extract skills (CSV or JSON). Supports synonyms and counts all occurrences.
    """
    import json
    import re

    if not os.path.exists(skills_file):
        raise FileNotFoundError(f"Skill file not found: {skills_file}")

    # --- Load skills
    if skills_file.lower().endswith(".json"):
        with open(skills_file, "r", encoding="utf-8") as f:
            skills_data = json.load(f)
        skill_dict = {
            item["skill"].lower(): [s.lower() for s in item.get("synonyms", [])]
            for item in skills_data
        }
    else:
        data = pd.read_csv(skills_file)
        cols = [c.lower().strip() for c in data.columns]
        skill_dict = {c: [] for c in cols}

    # --- Prepare text
    text = " ".join([t.text.lower() for t in nlp_doc])
    counts = {}

    # --- Count all matches (canonical + synonyms)
    for canonical, synonyms in skill_dict.items():
        patterns = [canonical] + synonyms
        total_count = 0
        for term in patterns:
            pattern = r"\b" + r"\s+".join(map(re.escape, term.split())) + r"\b"
            matches = re.findall(pattern, text)
            total_count += len(matches)
        if total_count > 0:
            counts[canonical] = total_count

    # --- Return sorted list of dicts
    return [
        {"skill": k.capitalize(), "count": v}
        for k, v in sorted(counts.items(), key=lambda x: x[1], reverse=True)
    ]

