# data_pipeline/pdf_parser2/api.py
from __future__ import annotations
from typing import Dict, Any, Optional
from pathlib import Path
import tempfile, os

from .reader import ResumeReader
from .parse_basics import parse_basics
from .parse_education import parse_education
from .parse_experience import parse_experience
from .parse_skills import parse_skills


def parse_from_bytes(file_bytes: bytes, filename: Optional[str] = None) -> Dict[str, Any]:
    """
    Parse resume from in-memory bytes (PDF or DOCX).

    Writes a temporary file (for parsers that need a path),
    extracts text, runs all sub-parsers, and removes the temp file safely.
    """
    suffix = Path(filename).suffix if filename else ""

    # ✅ always define result first
    result: Dict[str, Any] = {
        "basic_info": {},
        "education": [],
        "work_experience": [],
        "technical_skills": [],
        "soft_skills": [],
    }

    # ✅ write to temp file and close before reading
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(file_bytes)
        tmp_path = tmp.name

    try:
        # 1️⃣ extract text
        reader = ResumeReader()
        lines = reader.read(tmp_path)
        text = "\n".join(ln for ln in lines if ln)

        # 2️⃣ individual parsers
        try:
            result["basic_info"] = parse_basics(text)
        except Exception as e:
            print(f"[WARN] Basic info parsing failed: {e}")

        try:
            result["education"] = parse_education(text)
        except Exception as e:
            print(f"[WARN] Education parsing failed: {e}")

        try:
            result["work_experience"] = parse_experience(text)
        except Exception as e:
            print(f"[WARN] Experience parsing failed: {e}")

        try:
            # parse_skills expects a path
            result["technical_skills"] = parse_skills(tmp_path)
        except Exception as e:
            print(f"[WARN] Skill parsing failed: {e}")

        return result

    finally:
        # ✅ cleanup
        try:
            os.remove(tmp_path)
        except OSError:
            pass
