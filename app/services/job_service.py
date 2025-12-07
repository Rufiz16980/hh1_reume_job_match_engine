import json
import os
import uuid
from datetime import datetime
from app.utils.config import settings
from app.utils.logging import get_logger
from app.utils.logger_kafka import log_event

log = get_logger(__name__)

# Local JSON store for saved jobs
SAVED_JOBS_FILE = os.path.join(settings.DATA_DIR, "saved_jobs.json")


def _load_jobs() -> dict:
    """Load saved jobs safely from JSON file."""
    if not os.path.exists(SAVED_JOBS_FILE):
        return {}
    try:
        with open(SAVED_JOBS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        log.warning("[JOB_SERVICE] ⚠️ Failed to read saved_jobs.json, resetting file.")
        return {}


def _save_jobs(data: dict):
    """Persist jobs to JSON file."""
    os.makedirs(os.path.dirname(SAVED_JOBS_FILE), exist_ok=True)
    with open(SAVED_JOBS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# --------------------------------------------------------------------------
# ✅ Core Operations
# --------------------------------------------------------------------------

def save_job(user_id: str, job_data: dict):
    """
    Save a job with full metadata for a specific user.
    Avoids overwriting other saved jobs.
    """
    all_jobs = _load_jobs()
    user_jobs = all_jobs.get(user_id, {})

    # Normalize / generate job_id
    job_id = str(job_data.get("id") or uuid.uuid4())
    job_data["id"] = job_id

    # Always preserve full metadata
    job_data = {
        "id": job_id,
        "title": job_data.get("title", "Untitled Job"),
        "company": job_data.get("company", "Unknown Company"),
        "url": job_data.get("url"),
        "score": job_data.get("score", 0.0),
        "saved_at": datetime.utcnow().isoformat()
    }

    # Save under unique job_id without replacing unrelated ones
    user_jobs[job_id] = job_data
    all_jobs[user_id] = user_jobs
    _save_jobs(all_jobs)

    log.info(f"[JOB_SERVICE] 💾 Saved job {job_id} for user {user_id}")
    log_event("job_saved", entity_id=job_id, user_id=user_id, metadata=job_data)
    return {"status": "saved", "job_id": job_id}


def unsave_job(user_id: str, job_id: str):
    """Remove a single saved job."""
    all_jobs = _load_jobs()
    user_jobs = all_jobs.get(user_id, {})

    if job_id in user_jobs:
        removed_job = user_jobs.pop(job_id)
        all_jobs[user_id] = user_jobs
        _save_jobs(all_jobs)

        log.info(f"[JOB_SERVICE] 🗑️ Unsaved job {job_id} for user {user_id}")
        log_event("job_unsaved", entity_id=job_id, user_id=user_id, metadata=removed_job)
        return {"status": "unsaved", "job_id": job_id}

    log.warning(f"[JOB_SERVICE] ⚠️ Job {job_id} not found for user {user_id}")
    return {"status": "not_found", "job_id": job_id}


def list_saved_jobs(user_id: str):
    """Return all saved jobs for a given user (with metadata)."""
    all_jobs = _load_jobs()
    jobs = list(all_jobs.get(user_id, {}).values())
    log.info(f"[JOB_SERVICE] 📦 Retrieved {len(jobs)} saved jobs for user {user_id}")

    log_event("saved_jobs_viewed", user_id=user_id, metadata={"count": len(jobs)})
    return jobs


def delete_all_jobs(user_id: str):
    """Delete all saved jobs for a user."""
    all_jobs = _load_jobs()
    count = len(all_jobs.get(user_id, {}))
    all_jobs[user_id] = {}
    _save_jobs(all_jobs)

    log.info(f"[JOB_SERVICE] 🧹 Deleted all {count} saved jobs for user {user_id}")
    log_event("jobs_deleted_all", user_id=user_id, metadata={"count": count})
    return {"status": "deleted_all", "count": count}
