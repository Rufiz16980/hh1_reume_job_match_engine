import json
import re
from datetime import datetime
from dateutil.relativedelta import relativedelta
from pathlib import Path

# ================================================================
# PATHS
# ================================================================
BASE_DIR = Path(__file__).resolve().parent
SECTIONS_FILE = BASE_DIR / "sections.json"

# Load sections dynamically
try:
    with open(SECTIONS_FILE, "r", encoding="utf-8") as f:
        SECTION_HEADERS = json.load(f).get("section_headers", {})
except Exception as e:
    print(f"[WARNING] Failed to load sections.json: {e}")
    SECTION_HEADERS = {}

# ================================================================
# DATE PATTERN
# ================================================================
DATE_PATTERN = re.compile(
    r"("
    r"(?:\b(19|20)\d{2}\s*[–\-]\s*(?:\b(19|20)\d{2}\b|\b(?:Present|Current)\b))"
    r"|(?:\b(19|20)\d{2}\b)"
    r"|(?:\b(?:Spring|Summer|Fall|Autumn|Winter)\s+(?:19|20)\d{2}\b)"
    r"|(?:\b(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|"
    r"Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?)\s+(?:19|20)\d{2}\b)"
    r"|(?:\b(?:Present|Current)\b)"
    r")",
    flags=re.IGNORECASE
)

# ================================================================
# HELPERS
# ================================================================
def extract_dates(text: str):
    """Find all date-like strings (unique, ordered)."""
    matches = DATE_PATTERN.findall(text)
    dates = [m[0] for m in matches]
    seen, uniq = set(), []
    for d in dates:
        d = d.strip()
        if d not in seen:
            seen.add(d)
            uniq.append(d)
    return uniq


def parse_date(date_str: str):
    """Convert a date string into datetime."""
    date_str = date_str.strip().replace("–", "-").lower()
    if "present" in date_str or "current" in date_str:
        return datetime.now()
    for fmt in ("%b %Y", "%B %Y", "%m/%Y", "%Y"):
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None


def compute_total_experience(dates):
    """Sum total work duration (in years)."""
    total_months = 0
    for i in range(0, len(dates) - 1, 2):
        start, end = parse_date(dates[i]), parse_date(dates[i + 1])
        if start and end and end > start:
            diff = relativedelta(end, start)
            total_months += diff.years * 12 + diff.months
    return round(total_months / 12, 1)


def extract_section(text: str, section_keywords: list, stop_keywords: list):
    """Extract content of a section by keywords."""
    lines = text.split("\n")
    start_idx, end_idx = None, None

    for i, line in enumerate(lines):
        if any(k.lower() in line.lower() for k in section_keywords):
            start_idx = i
            break

    if start_idx is None:
        return None

    for j in range(start_idx + 1, len(lines)):
        if any(k.lower() in lines[j].lower() for k in stop_keywords):
            end_idx = j
            break

    if end_idx is None:
        end_idx = len(lines)
    return "\n".join(lines[start_idx:end_idx])


# ================================================================
# MAIN FUNCTION
# ================================================================
def parse_experience(text: str) -> str:
    """
    Extracts and sums up work experience duration (in years).
    1️⃣ Tries to find 'work_and_employment' section.
    2️⃣ Falls back to filtered full text if not found.
    3️⃣ Excludes education/training text.
    """

    # Extract section lists from JSON
    work_sections = SECTION_HEADERS.get("work_and_employment", [])
    education_sections = SECTION_HEADERS.get("education_and_training", [])

    # Try to isolate the Work section
    work_text = extract_section(text, work_sections, education_sections)

    # Plan B — fallback to full text minus education lines
    if not work_text:
        edu_keywords = ["university", "college", "school", "bachelor", "master", "degree"]
        filtered_lines = [
            line for line in text.split("\n")
            if not any(kw in line.lower() for kw in edu_keywords)
        ]
        work_text = "\n".join(filtered_lines)

    # Extract date strings
    dates = extract_dates(work_text)

    # Compute experience duration
    total_years = compute_total_experience(dates)

    # Format output
    if total_years == 0:
        result = "Not specified"
    elif total_years < 0.5:
        result = "Less than 1 year"
    else:
        result = f"{total_years} years"

    return result


# ================================================================
# DEBUG TEST (optional)
# ================================================================
if __name__ == "__main__":
    sample_text = """
    Work Experience
    Software Engineer — Jan 2020 – May 2022
    Senior Developer — Jun 2022 – Present

    Education
    BSc in Computer Science, ADA University (2017 – 2021)
    """
    print(parse_experience(sample_text))
