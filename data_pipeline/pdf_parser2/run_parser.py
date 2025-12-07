import json
import logging
import traceback
from pathlib import Path

# IMPORT PARSER MODULES
from .parse_basics import parse_basics
from .parse_education import parse_education
from .parse_experience import parse_experience
from .reader import ResumeReader
from .parse_skills import parse_skills  


# ------------------------------------------------------------
# LOGGER SETUP
# ------------------------------------------------------------
logger = logging.getLogger("resume_parser")
logger.setLevel(logging.DEBUG)

# Console handler
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
ch.setFormatter(formatter)
logger.addHandler(ch)

# ------------------------------------------------------------
# PATHS
# ------------------------------------------------------------
BASE_DIR = Path("F:/Projects/resume_matcher/data_pipeline")
INPUT_FILE = BASE_DIR / "data" / "pdfs" / "Experiment_CV.docx"
OUTPUT_JSON = BASE_DIR / "data" / "parsed_json" / "Experiment_CV_parsed.json"

# ------------------------------------------------------------
# MAIN PIPELINE
# ------------------------------------------------------------
def main():
    logger.info("--------------------------------------------------")
    logger.info("Starting Resume Parsing Pipeline...")
    logger.info(f"Input file: {INPUT_FILE}")
    logger.info("--------------------------------------------------")

    # --------------------------------------------------------
    # 0) READ FILE USING ResumeReader
    # --------------------------------------------------------
    try:
        reader = ResumeReader()
        lines = reader.read(str(INPUT_FILE))
        if not lines:
            logger.error(f"No text could be extracted from {INPUT_FILE}")
            return
        text = "\n".join(lines)
        logger.info(f"Successfully extracted {len(lines)} lines from {INPUT_FILE}")
    except Exception as e:
        logger.error(f"Failed to read resume file: {e}")
        logger.debug(traceback.format_exc())
        return

    final_result = {
        "basic_info": {},
        "education": [],
        "work_experience": [],
        "technical_skills": [],
        "soft_skills": []
    }

    # --------------------------------------------------------
    # 1) BASIC INFO
    # --------------------------------------------------------
    try:
        logger.info("---- Running BASIC INFO parser ----")
        final_result["basic_info"] = parse_basics(text)
    except Exception as e:
        logger.error(f"Basic info extraction FAILED: {e}")
        logger.debug(traceback.format_exc())

    # --------------------------------------------------------
    # 2) EDUCATION
    # --------------------------------------------------------
    try:
        logger.info("---- Running EDUCATION parser ----")
        final_result["education"] = parse_education(text)
    except Exception as e:
        logger.error(f"Education extraction FAILED: {e}")
        logger.debug(traceback.format_exc())

    # --------------------------------------------------------
    # 3) EXPERIENCE
    # --------------------------------------------------------
    try:
        logger.info("---- Running EXPERIENCE parser ----")
        final_result["work_experience"] = parse_experience(text)
    except Exception as e:
        logger.error(f"Experience extraction FAILED: {e}")
        logger.debug(traceback.format_exc())

    # --------------------------------------------------------
    # 4) SKILLS PARSER
    # --------------------------------------------------------
    try:
        logger.info("---- Running SKILLS parser ----")
        final_result["technical_skills"] = parse_skills(text)
        logger.info(f"Extracted {len(final_result['technical_skills'])} skills")
    except Exception as e:
        logger.error(f"Skills extraction FAILED: {e}")
        logger.debug(traceback.format_exc())

    # --------------------------------------------------------
    # SAVE JSON
    # --------------------------------------------------------
    try:
        OUTPUT_JSON.write_text(
            json.dumps(final_result, indent=4, ensure_ascii=False),
            encoding="utf-8"
        )
        logger.info(f"Output JSON saved to {OUTPUT_JSON}")
    except Exception as e:
        logger.error(f"Failed to write output JSON: {e}")
        logger.debug(traceback.format_exc())

    logger.info("--------------- PIPELINE COMPLETED ----------------")


if __name__ == "__main__":
    main()
