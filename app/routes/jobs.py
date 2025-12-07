from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.schemas.search_request import SearchAndMatchRequest
from app.schemas.job import RankedJob, JobPage
from app.services import search_service, match_service
from app.db import crud
from app.db.database import get_db
from app.utils.config import settings
from app.utils.logging import get_logger
import asyncio
import os

router = APIRouter(prefix="/jobs", tags=["jobs"])
log = get_logger(__name__)

# app/routes/jobs.py
from fastapi import APIRouter, HTTPException
from app.schemas.search_request import SearchAndMatchRequest
from app.schemas.job import RankedJob, JobPage
from app.services import search_service, match_service
from app.utils.logging import get_logger
from app.utils.config import settings
import os

router = APIRouter(prefix="/jobs", tags=["jobs"])
log = get_logger(__name__)

@router.post("/search_and_match", response_model=JobPage)
async def search_and_match(req: SearchAndMatchRequest):
    """
    End-to-end job pipeline:
      1) Resolve parsed resume path (DB or local)
      2) Run search pipeline
      3) Run match pipeline
      4) Paginate results
    """
    try:
        log.info(f"[MATCH] Starting pipeline for resume_id={req.resume_id}")

        # 🔍 Step 1: Resolve parsed resume JSON path
        if req.resume_id:
            parsed_path = os.path.join(
                settings.PARSED_DIR,
                f"{req.resume_id}_parsed.json"
            )
            log.info(f"[MATCH] Resolved parsed path: {parsed_path}")

            if not os.path.exists(parsed_path):
                raise HTTPException(
                    404, f"Parsed resume not found at {parsed_path}"
                )
        elif req.parsed_resume_path:
            parsed_path = req.parsed_resume_path
            log.info(f"[MATCH] Using provided parsed_resume_path: {parsed_path}")
        else:
            raise HTTPException(
                400, "Either 'resume_id' or 'parsed_resume_path' must be provided"
            )

        # ✅ Step 2: Run Search pipeline
        log.info(f"[SEARCH] Running search pipeline on {parsed_path}")
        search_results = await search_service.run_search_pipeline(parsed_path, limit_per_query=10)

        # ✅ Step 3: Run Match pipeline
        log.info(f"[MATCH] Running matching pipeline")
        ranked = match_service.run_match_pipeline_adapter(parsed_path, search_results)

        # Optional filtering
        top_k = req.filters.top_k if req.filters else 100
        ranked = ranked[:top_k]

        # ✅ Step 4: Paginate
        page = req.filters.page
        page_size = req.filters.page_size
        out = match_service.paginate(ranked, page, page_size)

        log.info(f"[MATCH] Completed. Total results={out['total']}")

        # ✅ Normalize structure in case items are strings or JSON-encoded dicts
        if out and "items" in out:
            normalized_items = []
            for i in out["items"]:
                if isinstance(i, dict):
                    normalized_items.append(i)
                elif isinstance(i, str):
                    import json
                    try:
                        decoded = json.loads(i)
                        if isinstance(decoded, dict):
                            normalized_items.append(decoded)
                        else:
                            normalized_items.append({"title": str(decoded), "company": None, "url": None, "score": 0.0})
                    except Exception:
                        normalized_items.append({"title": i, "company": None, "url": None, "score": 0.0})
            out["items"] = normalized_items
            
        items = [
            RankedJob(
                title=j.get("title", ""),
                company=j.get("company"),
                url=j.get("url") or "",
                score=float(j.get("score", 0.0)),
                explanation=j.get("explanation", {}),
                matched_skills=j.get("matched_skills", []),
            )
            for j in out["items"]
        ]

        return JobPage(
            page=out["page"],
            page_size=out["page_size"],
            total=out["total"],
            total_pages=out["total_pages"],
            items=items,
        )

    except HTTPException:
        raise
    except Exception as e:
        log.exception("[MATCH] search_and_match failed")
        raise HTTPException(status_code=500, detail=str(e))

# -------------------------------------------------------------------
# SECTION B — Job Persistence (Save / Unsave / Delete / View Saved)
# -------------------------------------------------------------------
from app.services.job_service import save_job, unsave_job, list_saved_jobs, delete_all_jobs

from fastapi import Request

from fastapi.responses import JSONResponse

@router.post("/save/{job_id}")
async def save_job_endpoint(job_id: str, user_id: str, request: Request):
    """
    Save a job by its ID or full JSON for a specific user (resume/session ID).
    Example:
      POST /jobs/save/128337776?user_id=<resume_id>
      OR
      POST /jobs/save/anystring?user_id=<resume_id> with full job JSON body.
    """
    try:
        job_data = await request.json()
    except Exception:
        job_data = {}

    job_data["id"] = job_data.get("id") or job_id

    try:
        result = save_job(user_id=user_id, job_data=job_data)
        return JSONResponse(content=result, status_code=200)
    except Exception as e:
        log.exception(f"[JOB_ROUTE] ❌ Failed to save job {job_id}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/unsave/{job_id}")
async def unsave_job_endpoint(user_id: str, job_id: str):
    """Remove a specific job from saved list."""
    return unsave_job(user_id=user_id, job_id=job_id)

@router.delete("/delete_all")
async def delete_all_jobs_endpoint(user_id: str):
    """Delete all saved jobs for a user."""
    return delete_all_jobs(user_id=user_id)

@router.get("/saved")
async def list_saved_jobs_endpoint(user_id: str):
    """List all saved jobs for a user."""
    return list_saved_jobs(user_id=user_id)
