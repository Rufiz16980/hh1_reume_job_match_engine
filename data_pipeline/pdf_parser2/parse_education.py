import logging
import re

import spacy
from .major_dictionary import MAJORS

# ------------------------------------------------------------
# LOGGER SETUP
# ------------------------------------------------------------
logger = logging.getLogger("parse_education")
logger.setLevel(logging.DEBUG)

if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setLevel(logging.DEBUG)
    formatter = logging.Formatter("%(asctime)s | %(levelname)s | [EDU] %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)

# ------------------------------------------------------------
# LOAD SPACY MODEL (en_core_web_md)
# ------------------------------------------------------------
logger.info("Loading spaCy model 'en_core_web_md' for EDUCATION parsing...")
try:
    nlp = spacy.load("en_core_web_md")
    logger.info("spaCy model 'en_core_web_md' loaded successfully.")
except Exception as e:
    logger.error("Failed to load spaCy model 'en_core_web_md'.", exc_info=True)
    # We still define nlp as None to avoid crashes
    nlp = None

# ------------------------------------------------------------
# DEGREE DICTIONARY (canonical labels)
# ------------------------------------------------------------
DEGREE_MAP = {
    "bachelor": "Bachelor",
    "bachelor's": "Bachelor",
    "ba": "Bachelor",
    "b.a.": "Bachelor",
    "bsc": "Bachelor",
    "b.sc.": "Bachelor",
    "bs": "Bachelor",
    "undergraduate": "Bachelor",

    "master": "Master",
    "master's": "Master",
    "ma": "Master",
    "m.a.": "Master",
    "msc": "Master",
    "m.sc.": "Master",
    "ms": "Master",
    "graduate": "Master",

    "phd": "PhD",
    "ph.d.": "PhD",
    "doctorate": "PhD",
    "doctoral": "PhD",

    "high school": "High School",
    "secondary school": "High School",
    "lyceum": "High School",

    "exchange program": "Exchange Program",
    "exchange student": "Exchange Program",
    "erasmus": "Exchange Program",
}

# Precompute lowered majors
MAJORS_LOWER = [m.lower() for m in MAJORS]

# ------------------------------------------------------------
# DATE REGEX
# ------------------------------------------------------------
DATE_PATTERN = re.compile(
    r"("
    r"(?:\b(19|20)\d{2}\s*[–\-]\s*(19|20)\d{2}\b)"                      # 2011-2022 / 2011 – 2022
    r"|(?:\b(19|20)\d{2}\b)"                                           # single year
    r"|(?:\b(?:Spring|Summer|Fall|Autumn|Winter)\s+(?:19|20)\d{2}\b)"  # Fall 2024
    r"|(?:\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?)\s+(?:19|20)\d{2}\b)"                # September 2021
    r"|(?:\b(?:Expected|Exp\.)\s+[A-Z][a-z]+\s+(?:19|20)\d{2}\b)"      # Expected May 2026
    r")"
)

# ------------------------------------------------------------
# KEYWORDS TO FIND EDUCATION BLOCKS
# ------------------------------------------------------------
EDU_TRIGGERS = [
    "university",
    "college",
    "academy",
    "institute",
    "school",
    "lyceum",
    "faculty",
    "campus",
]

STOP_HEADERS = [
    "experience",
    "work experience",
    "skills",
    "projects",
    "training",
    "trainings",
    "trainings & courses",
    "training & courses",
    "courses",
]

# blocks that are probably experience, not education
EXPERIENCE_EXCLUSION = [
    "president",
    "vice",
    "intern",
    "internship",
    "club",
    "conference",
    "manager",
    "assistant",
]


def parse_education(resume_text: str):
    """
    Parse education entries from resume text.

    Returns a list of dicts:
    {
        "description": str,
        "degree": [str],
        "major": [str],
        "date": [str],
        "university": [str],
        "location": [str],
    }
    """
    logger.info("----------------------------------------------------")
    logger.info("Starting EDUCATION parsing...")
    if not nlp:
        logger.error("spaCy model is not loaded. Returning empty education list.")
        return []
    
    # 🧹 Clean up spacing and line breaks globally
    resume_text = re.sub(r"[ \t]{2,}", " ", resume_text)   # collapse multiple spaces/tabs
    resume_text = re.sub(r"\s*\n\s*", "\n", resume_text)   # clean stray newlines

    # Normalize line endings
    lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
    logger.info(f"Total non-empty lines in resume: {len(lines)}")

    # 1) Detect candidate education blocks
    blocks = _find_education_blocks(lines)
    logger.info(f"Detected {len(blocks)} potential education blocks (before filtering).")

    education_entries = []

    for idx, block_text in enumerate(blocks, start=1):
        logger.info(f"[Block {idx}] ------------------------------------------")
        logger.info(f"[Block {idx}] Raw block text:\n{block_text}")

        lower_block = block_text.lower()

        # Skip blocks that look like work experience / club roles
        if any(word in lower_block for word in EXPERIENCE_EXCLUSION):
            logger.info(f"[Block {idx}] Skipped as likely WORK EXPERIENCE (contains experience keywords).")
            continue

        entry = {
            "description": block_text.strip(),
            "degree": [],
            "major": [],
            "date": [],
            "university": [],
            "location": [],
        }

        doc = nlp(block_text)

        # UNIVERSITY (ORG entities)
        universities = _extract_universities(doc)
        entry["university"] = universities
        logger.info(f"[Block {idx}] Universities detected: {universities}")

        # LOCATION (GPE entities)
        locations = _extract_locations(doc)
        entry["location"] = locations
        logger.info(f"[Block {idx}] Locations detected: {locations}")

        # DATES
        dates = _extract_dates(block_text)
        entry["date"] = dates
        logger.info(f"[Block {idx}] Dates detected: {dates}")

        # DEGREE
        degrees = _extract_degrees(block_text)
        entry["degree"] = degrees
        logger.info(f"[Block {idx}] Degrees detected: {degrees}")

        # MAJOR (dictionary-based, but excluding coursework part)
        majors = _extract_majors(block_text)
        entry["major"] = majors
        logger.info(f"[Block {idx}] Majors detected: {majors}")

        education_entries.append(entry)

    logger.info("Finished EDUCATION parsing.")
    logger.info("----------------------------------------------------")
    return education_entries


# ------------------------------------------------------------
# HELPER FUNCTIONS
# ------------------------------------------------------------

def _find_education_blocks(lines):
    """
    Given resume lines, group them into education-related blocks.
    We look for trigger words and take a small window around them,
    stopping at common section headers.
    """
    blocks = []
    used_indices = set()

    for i, line in enumerate(lines):
        lower = line.lower()
        if any(trigger in lower for trigger in EDU_TRIGGERS):
            if i in used_indices:
                continue

            window_lines = [line]
            for j in range(i + 1, min(i + 6, len(lines))):
                if j in used_indices:
                    continue

                next_lower = lines[j].lower()
                # Stop if next line clearly starts a different major section like 'Experience', 'Trainings', etc.
                if any(next_lower.startswith(h) for h in STOP_HEADERS):
                    break

                window_lines.append(lines[j])
                used_indices.add(j)

            used_indices.add(i)
            block_text = " ".join(window_lines)
            blocks.append(block_text)

    return blocks


def _extract_universities(doc):
    """
    Extract ORG entities that look like educational institutions.
    Trim trailing degree / program text like 'Bachelor in Computer Science'.
    """
    universities = []
    KEYWORDS = ["university", "college", "academy", "institute", "school", "lyceum"]

    for ent in doc.ents:
        if ent.label_ == "ORG":
            text = ent.text.strip()
            lower = text.lower()

            if any(word in lower for word in KEYWORDS):
                # Trim after main keyword (e.g. 'ADA University Bachelor in Computer Science' -> 'ADA University')
                for kw in KEYWORDS:
                    idx = lower.find(kw)
                    if idx != -1:
                        end = idx + len(kw)
                        text = text[:end]
                        lower = text.lower()
                        break

                if text not in universities:
                    universities.append(text)

    return universities


def _extract_locations(doc):
    """
    Extract location entities (GPE).
    """
    locations = []
    for ent in doc.ents:
        if ent.label_ == "GPE":
            text = ent.text.strip()
            if text not in locations:
                locations.append(text)
    return locations


def _extract_dates(text):
    """
    Extract date-like patterns from text using regex.
    Supports:
    - 2011-2022, 2011 – 2022
    - 2017
    - Fall 2024
    - September 2021
    - Expected May 2026
    """
    matches = DATE_PATTERN.findall(text)
    dates = [m[0] for m in matches]
    seen = set()
    unique_dates = []
    for d in dates:
        if d not in seen:
            seen.add(d)
            unique_dates.append(d)
    return unique_dates


def _extract_degrees(text):
    """
    Extract degrees by scanning for known degree keywords.
    Uses word-boundary regex to avoid substrings like 'ma' in 'programming'.
    Applies precedence rules:
    - If 'Exchange Program' present, keep only that.
    - If 'High School' present, keep only that.
    """
    degrees_found = []
    lower = text.lower()

    for key, canonical in DEGREE_MAP.items():
        # match whole word / phrase
        pattern = r"\b" + re.escape(key) + r"\b"
        if re.search(pattern, lower) and canonical not in degrees_found:
            degrees_found.append(canonical)

    # precedence rules
    if "Exchange Program" in degrees_found:
        logger.debug("Degree resolution: 'Exchange Program' found, discarding other degrees.")
        return ["Exchange Program"]

    if "High School" in degrees_found:
        logger.debug("Degree resolution: 'High School' found, discarding other degrees.")
        return ["High School"]

    return degrees_found


def _extract_majors(text):
    """
    Extract majors using dictionary only (no heuristic),
    but ignore the coursework/training part of the block.
    """
    # Remove coursework / courses / trainings section from text for major detection
    split_pattern = re.compile(
        r"(?i)selected coursework|coursework:|selected courses|intro to|online courses|trainings? & courses|trainings?:|courses:"
    )
    parts = split_pattern.split(text, maxsplit=1)
    major_text = parts[0] if parts else text

    logger.debug(f"Major detection will use text (before coursework removal): {text}")
    logger.debug(f"Major detection cleaned text: {major_text}")

    majors_found = []
    lower_text = major_text.lower()

    for major, major_lower in zip(MAJORS, MAJORS_LOWER):
        if major_lower in lower_text:
            majors_found.append(major)

    majors_unique = []
    seen = set()
    for m in majors_found:
        if m not in seen:
            seen.add(m)
            majors_unique.append(m)

    return majors_unique
