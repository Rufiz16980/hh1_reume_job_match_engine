from .skills_parser.parser import SimpleResumeParser
from .reader import ResumeReader
import logging, re, unicodedata, tempfile
from pathlib import Path
from collections import Counter
from nltk.stem import PorterStemmer

logger = logging.getLogger("resume_parser.skills")
ps = PorterStemmer()


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = re.sub(r"[-–—_/]", " ", text.lower())
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_skills(input_data) -> list[dict]:
    """
    Extracts skills from a resume (PDF, DOCX, or image) using ResumeReader for robust decoding.
    Falls back to SimpleResumeParser on cleaned text.
    """
    try:
        # 🔹 Convert any input (path or raw text) into cleaned plain text
        reader = ResumeReader()

        if isinstance(input_data, (str, Path)) and Path(input_data).exists():
            # Let ResumeReader auto-detect type (.pdf, .docx, .jpg, etc.)
            lines = reader.read(str(input_data))
            text = "\n".join(lines)
        elif isinstance(input_data, str):
            text = input_data
        else:
            raise TypeError("Unsupported input type for parse_skills")

        # 🔹 Write temp text file for SimpleResumeParser
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt", mode="w", encoding="utf-8") as tmp:
            tmp.write(text)
            tmp_path = tmp.name

        # 🔹 Extract skills
        parser = SimpleResumeParser(tmp_path)
        data = parser.get_extracted_data()
        skills = data.get("skills", [])

        if not text.strip():
            logger.warning("Resume text appears empty — input may be malformed or image-based.")

        logger.info(f"Extracted {len(skills)} skills.")
        return skills

    except Exception as e:
        logger.error(f"Skill parsing failed: {e}", exc_info=True)
        return []
