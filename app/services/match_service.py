# app/services/match_service.py
import os
import json
import tempfile
import uuid
from data_pipeline.matcher.run_match import run_matching_pipeline
from data_pipeline.searcher.schemas import SearchOutput
from app.utils.logging import get_logger
from app.utils.resource_manager import Cleaner
from app.utils.config import settings               # ✅ new
from app.utils.logger_kafka import log_event  # ✅ new

log = get_logger(__name__)

def run_match_pipeline_adapter(parsed_resume_path: str, search_results: SearchOutput, session_id: str | None = None):
    """
    Adapter between the search pipeline (in-memory SearchOutput)
    and the matching pipeline (which expects JSON file paths).

    - Saves temporary search results JSON.
    - Runs the matching pipeline.
    - Always deletes the temporary file afterward.
    """
    session_id = session_id or str(uuid.uuid4())
    log.info(f"[MATCH_ADAPTER:{session_id}] → Starting match pipeline")

    # ✅ Validate inputs
    if not parsed_resume_path or not os.path.exists(parsed_resume_path):
        raise FileNotFoundError(f"[MATCH_ADAPTER:{session_id}] Parsed resume not found: {parsed_resume_path}")
    if not hasattr(search_results, "jobs"):
        raise ValueError(f"[MATCH_ADAPTER:{session_id}] Invalid search_results (no jobs).")

    tmp_path = None
    try:
        # 🧾 Step 1: Save SearchOutput.jobs to temporary JSON
        tmp_dir = getattr(settings, "TEMP_DIR", None)
        with tempfile.NamedTemporaryFile("w", suffix="_search.json", delete=False, encoding="utf-8", dir=tmp_dir) as tmpf:
            json.dump([job.__dict__ for job in search_results.jobs], tmpf, ensure_ascii=False, indent=2)
            tmp_path = tmpf.name
        log.info(f"[MATCH_ADAPTER:{session_id}] Temporary search results saved at {tmp_path}")

        # 🧩 Step 2: Run matching pipeline
        log.info(f"[MATCH_ADAPTER:{session_id}] Executing run_matching_pipeline for {parsed_resume_path}")
        results = run_matching_pipeline(parsed_resume_path, tmp_path)
        # If pipeline returned a path, load the JSON now
        if isinstance(results, str) and os.path.exists(results):
            with open(results, "r", encoding="utf-8") as f:
                results = json.load(f)  
        # ✅ Ensure every job has a stable ID extracted from its URL if missing
        import re
        for job in results:
            if "id" not in job or not job["id"]:
                url = job.get("url", "")
                match = re.search(r'/vacancy/(\d+)', url)
                if match:
                    job["id"] = match.group(1)         
        total_ranked = len(results)
        log.info(f"[MATCH_ADAPTER:{session_id}] ✅ Matching completed ({total_ranked} ranked jobs).")

        # ✅ Kafka event emission for analytics / logging
        log_event(
            "match_completed",
            entity_id=session_id,
            metadata={
                "resume_path": parsed_resume_path,
                "jobs_ranked": total_ranked
            }
        )

        # Return the ranked jobs as a list of dicts
        return results


    except Exception as e:
        log.exception(f"[MATCH_ADAPTER:{session_id}] ❌ Matching failed — {e}")
        raise

    finally:
        # 🧹 Always remove temp JSON
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)
            log.info(f"[MATCH_ADAPTER:{session_id}] Temp file deleted: {tmp_path}")

def paginate(items, page: int = 1, page_size: int = 10):
    """Simple pagination helper."""
    start = (page - 1) * page_size
    end = start + page_size
    total = len(items)
    return {
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": (total + page_size - 1) // page_size,
        "items": items[start:end],
    }
