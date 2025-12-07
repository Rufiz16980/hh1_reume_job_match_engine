from fastapi import APIRouter, Query
from app.services import hh_api, cache, ingestion
from app.utils.config import settings
import asyncio

router = APIRouter(prefix="/search", tags=["search"])


@router.get("/jobs")
async def search_jobs_route(
    q: str = Query(..., min_length=2),
    area: int = settings.HH_DEFAULT_AREA,
    per_page: int = 20,
    page: int = 0,
):
    """
    Search for jobs via HeadHunter API.
    - Caches results in Redis for 10 minutes
    - Asynchronously ingests data into Kafka (background)
    """
    payload = {"q": q, "area": area, "per_page": per_page, "page": page}

    # Try cache first
    cached = cache.get("hh_jobs", payload)
    if cached:
        return {"items": cached, "cached": True}

    # Fetch from HH API
    items = await hh_api.search_jobs(q, area, per_page, page)

    # Transform minimal job info for response
    result = [
        {
            "id": it.get("id"),
            "title": it.get("name"),
            "company": (it.get("employer") or {}).get("name"),
            "area": (it.get("area") or {}).get("name"),
            "salary": it.get("salary"),
            "url": it.get("alternate_url"),
        }
        for it in items
    ]

    # Cache for 10 minutes
    cache.set("hh_jobs", payload, result, ttl=600)

    # Kick off ingestion asynchronously (non-blocking)
    asyncio.create_task(asyncio.to_thread(ingestion.ingest_jobs, q))

    return {"items": result, "cached": False}
