import asyncio, datetime as dt
from fastapi import FastAPI
from app.routes import auth, resume, search, jobs
from app.db.database import SessionLocal
from app.db.crud import delete_expired_sessions
from app.utils.config import settings
from app.utils.resource_manager import Cleaner, CacheController  
from app.utils.logging import get_logger
from app.services.job_service import SAVED_JOBS_FILE
import os

log = get_logger(__name__)

app = FastAPI(title=settings.APP_NAME)


@app.on_event("startup")
async def startup():
    async def db_cleanup_task():
        """Periodically cleans up expired DB sessions."""
        await asyncio.sleep(5)
        while True:
            try:
                with SessionLocal() as db:
                    delete_expired_sessions(db, dt.datetime.utcnow())
                    log.info("[DB] ✅ Session cleanup successful.")
            except Exception as e:
                log.warning(f"[DB] ⚠️ Cleanup skipped: {e}")
            await asyncio.sleep(3600)  # run every hour

    async def resource_cleanup_task():
        """Regularly cleans caches and temp files."""
        await asyncio.sleep(10)
        while True:
            try:
                log.info("[CLEANER] 🧹 Running scheduled resource maintenance...")
                Cleaner.cleanup_ranked_results()
                CacheController.cleanup_old_searches(max_age_hours=48)
                Cleaner.cleanup_parsed_and_uploads()
                Cleaner.summarize_state()
                log.info("[CLEANER] ✅ Resource maintenance completed.")
            except Exception as e:
                log.warning(f"[CLEANER] ⚠️ Maintenance failed: {e}")
            await asyncio.sleep(3600 * 6)  # run every 6 hours

    # 🔹 Schedule both background tasks
    try:
        asyncio.create_task(db_cleanup_task())
        asyncio.create_task(resource_cleanup_task())
        log.info("[INFO] ⚙️ Background cleanup tasks scheduled.")
    except Exception as e:
        log.info(f"[WARN] ⚠️ Could not start cleanup tasks: {e}")

    # ✅ One-time startup resource check
    try:
        log.info("[INIT] 🧩 Initializing local resources...")
        Cleaner.summarize_state()
        CacheController.cleanup_old_searches(max_age_hours=48)
        log.info("[INIT] ✅ Resource state initialized.")
    except Exception as e:
        log.warning(f"[INIT] ⚠️ Resource initialization failed: {e}")


@app.on_event("shutdown")
async def shutdown():
    """On server shutdown — clean ephemeral data."""
    try:
        log.info("[SHUTDOWN] 🧹 Cleaning temporary and ranked result files...")
        Cleaner.cleanup_ranked_results()
        Cleaner.summarize_state()

        # Clean up saved jobs (clear or delete the saved_jobs.json file)
        if os.path.exists(SAVED_JOBS_FILE):
            os.remove(SAVED_JOBS_FILE)  # Delete the file entirely
            log.info(f"[SHUTDOWN] ✅ Deleted saved jobs file: {SAVED_JOBS_FILE}")

        log.info("[SHUTDOWN] ✅ Cleanup complete.")
    except Exception as e:
        log.warning(f"[SHUTDOWN] ⚠️ Failed to clean temporary files: {e}")


# Routers
app.include_router(auth.router)
app.include_router(resume.router)
app.include_router(search.router)
app.include_router(jobs.router)
