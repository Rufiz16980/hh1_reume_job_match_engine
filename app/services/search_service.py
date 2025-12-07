from data_pipeline.searcher.run_search import run_search_pipeline_async
from app.utils.config import settings
from app.utils.logging import get_logger
from app.utils.resource_manager import CacheController, Cleaner
from fastapi import HTTPException
from app.utils.logger_kafka import log_event
import os
import uuid

log = get_logger(__name__)

async def run_search_pipeline(resume_path: str, limit_per_query: int = getattr(settings, "DEFAULT_LIMIT_PER_QUERY", 5), resume_id: str | None = None):
    """Runs the HH search pipeline (async) and caches results."""
    session_id = str(uuid.uuid4())
    try:
        log.info(f"[SEARCH:{session_id}] → Starting search for resume={resume_path}")

        # ✅ File check
        if not os.path.exists(resume_path):
            raise FileNotFoundError(f"Resume path not found: {resume_path}")

        # ✅ Run the async pipeline
        search_output = await run_search_pipeline_async(resume_path, limit_per_query)
        log.info(f"[SEARCH:{session_id}] ✅ Completed with {len(search_output.jobs)} jobs and {len(search_output.queries)} queries")

        # 🧭 Emit Kafka event for analytics
        try:
            log_event(
                "search_initiated",
                entity_id=session_id,
                metadata={
                    "resume_path": resume_path,
                    "total_jobs": len(search_output.jobs),
                    "total_queries": len(search_output.queries)
                }
            )
        except Exception as e:
            log.warning(f"[SEARCH:{session_id}] ⚠️ Failed to emit Kafka event: {e}")
            
        # ✅ Cache the results
        try:
            CacheController.save_search_results(resume_id or resume_path, search_output, session_id=session_id)
        except Exception as e:
            log.warning(f"[SEARCH] ⚠️ Failed to cache search results: {e}")

        # ✅ Log current resource state
        Cleaner.summarize_state()
        return search_output

    except Exception as e:
        log.exception(f"[SEARCH] ❌ Pipeline crashed for {resume_path} — {e}")
        raise HTTPException(status_code=500, detail=f"Search pipeline failed: {e}")
