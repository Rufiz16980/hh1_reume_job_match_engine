# app/utils/resource_manager.py
"""
Unified Resource Management & Cleanup System
--------------------------------------------
Handles:
  • Storage resolution (DB vs. local)
  • Cached search result rotation (up to MAX_CACHE)
  • Flexible cleanup of uploads, parsed JSONs, and ranked results
  • Session-aware logging for debugging and audit
"""

import os
import json
import glob
import time
from datetime import datetime
from collections import deque
from app.utils.logging import get_logger
from app.db import crud
from app.utils.config import settings

log = get_logger(__name__)


# ───────────────────────────────────────────────────────────────
# 🧩 STORAGE RESOLVER
# ───────────────────────────────────────────────────────────────
class StorageResolver:
    """Resolves whether to use DB or local files for resumes."""

    @staticmethod
    def get_resume_path(resume_id: str, db):
        log.info(f"[StorageResolver] Resolving path for resume_id={resume_id}")
        # Try DB first
        try:
            record = crud.get_uploaded_file_path(resume_id, db)
            if record and os.path.exists(record):
                log.info(f"[StorageResolver] ✅ Using DB path: {record}")
                return record
        except Exception as e:
            log.warning(f"[StorageResolver] ⚠️ DB lookup failed: {e}")

        # Fallback: local uploads
        candidates = [
            os.path.join(settings.UPLOADS_DIR, f"{resume_id}.pdf"),
            os.path.join(settings.UPLOADS_DIR, f"{resume_id}.docx"),
            os.path.join(settings.PARSED_DIR, f"{resume_id}_parsed.json"),
        ]
        for path in candidates:
            if os.path.exists(path):
                log.info(f"[StorageResolver] ✅ Using local path: {path}")
                return path

        log.error(f"[StorageResolver] ❌ No file found for {resume_id}")
        raise FileNotFoundError(f"No resume found for id={resume_id}")


# ───────────────────────────────────────────────────────────────
# 💾 CACHE CONTROLLER
# ───────────────────────────────────────────────────────────────
class CacheController:
    """Manages persisted search results with a capped stack of MAX_CACHE."""

    CACHE_FILE = os.path.join(settings.SEARCH_RESULTS_DIR, "results_cache.json")
    MAX_CACHE = 1000

    @classmethod
    def _load_cache(cls):
        if not os.path.exists(cls.CACHE_FILE):
            log.info("[CacheController] No existing cache file found.")
            return deque()
        try:
            with open(cls.CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                log.info(f"[CacheController] Loaded {len(data)} cached search entries.")
                return deque(data, maxlen=cls.MAX_CACHE)
        except Exception as e:
            log.error(f"[CacheController] Failed to read cache file: {e}")
            return deque()

    @classmethod
    def _save_cache(cls, cache):
        os.makedirs(settings.SEARCH_RESULTS_DIR, exist_ok=True)
        with open(cls.CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(list(cache), f, ensure_ascii=False, indent=2)
        log.info(f"[CacheController] Saved {len(cache)} cached search entries → {cls.CACHE_FILE}")

    @classmethod
    def save_search_results(cls, resume_id: str, search_output, session_id: str | None = None):
        """Save search results, maintaining stack size and logging details."""
        log.info(f"[CacheController] Saving search results for resume_id={resume_id}, session={session_id}")
        cache = cls._load_cache()
        before_count = len(cache)
    
        # Deduplicate jobs by ID before saving
        raw_jobs = [j.__dict__ for j in getattr(search_output, "jobs", [])]
        seen = set()
        unique_jobs = []
        for job in raw_jobs:
            jid = job.get("id")
            if jid and jid not in seen:
                seen.add(jid)
                unique_jobs.append(job)
    
        entry = {
            "resume_id": resume_id,
            "timestamp": datetime.utcnow().isoformat(),
            "session_id": session_id,
            "queries": getattr(search_output, "queries", []),
            "jobs": unique_jobs,
        }
    
        cache.appendleft(entry)
        added = 1
        while len(cache) > cls.MAX_CACHE:
            removed = cache.pop()
            log.info(f"[CacheController] 🔁 Evicted old entry (resume_id={removed.get('resume_id')})")
    
        cls._save_cache(cache)
        log.info(
            f"[CacheController] Cache stats: before={before_count}, added={added}, after={len(cache)} (deduped {len(raw_jobs)-len(unique_jobs)} jobs)"
        )


    @classmethod
    def cleanup_old_searches(cls, max_age_hours=48):
        """Remove search entries older than `max_age_hours`."""
        log.info(f"[CacheController] Cleaning old cache entries older than {max_age_hours}h...")
        cache = cls._load_cache()
        now = datetime.utcnow()
        filtered = deque(
            [e for e in cache if (now - datetime.fromisoformat(e["timestamp"])).total_seconds() < max_age_hours * 3600],
            maxlen=cls.MAX_CACHE,
        )
        removed = len(cache) - len(filtered)
        if removed:
            cls._save_cache(filtered)
            log.info(f"[CacheController] 🧹 Removed {removed} stale search entries.")
        else:
            log.info("[CacheController] No expired entries to clean.")


# ───────────────────────────────────────────────────────────────
# 🧹 CLEANER
# ───────────────────────────────────────────────────────────────
class Cleaner:
    """Handles deletion of temporary resources."""

    @staticmethod
    def cleanup_ranked_results():
        """
        Cleanup ranked results only during shutdown,
        not immediately after matching.
        """
        pattern = os.path.join(settings.MATCH_RESULTS_DIR, "results_ranked*.json")
        files = glob.glob(pattern)
        log.info(f"[Cleaner] (Deferred) Ranked results found: {len(files)} file(s). Keeping until shutdown.")

    @staticmethod
    def cleanup_parsed_and_uploads(session_id: str | None = None):
        """Remove uploaded PDFs and parsed JSONs; log detailed session info."""
        targets = []
        for folder in [settings.UPLOADS_DIR, settings.PARSED_DIR]:
            if not os.path.exists(folder):
                continue
            for path in glob.glob(os.path.join(folder, "*")):
                targets.append(path)
    
        before_count = len(targets)
        log.info(f"[Cleaner] Session={session_id or 'N/A'} — Found {before_count} candidate files to clean.")
        deleted = 0
        for path in targets:
            try:
                os.remove(path)
                deleted += 1
                log.info(f"[Cleaner] Session={session_id or 'N/A'} — 🧹 Deleted {path}")
            except Exception as e:
                log.warning(f"[Cleaner] ⚠️ Could not delete {path}: {e}")
    
        log.info(f"[Cleaner] Session={session_id or 'N/A'} — Completed cleanup. deleted={deleted}/{before_count}")
    

    @staticmethod
    def summarize_state():
        """Log current resource counts for debugging."""
        counts = {
            "uploads": len(glob.glob(os.path.join(settings.UPLOADS_DIR, "*"))),
            "parsed": len(glob.glob(os.path.join(settings.PARSED_DIR, "*"))),
            "search_cache": len(glob.glob(os.path.join(settings.SEARCH_RESULTS_DIR, "*.json"))),
            "ranked_results": len(glob.glob(os.path.join(settings.MATCH_RESULTS_DIR, "*.json"))),
        }
        log.info(f"[Cleaner] Resource summary: {counts}")
        return counts
