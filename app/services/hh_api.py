import httpx
from app.utils.config import settings
from app.utils.logging import get_logger

log = get_logger(__name__)

async def search_jobs(query: str, area: int, per_page: int, page: int) -> list[dict]:
    params = {"text": query, "area": area, "per_page": per_page, "page": page}
    headers = {"User-Agent": f"{settings.APP_NAME}/1.0"}
    async with httpx.AsyncClient(timeout=10) as client:
        resp = await client.get(settings.HH_BASE_URL, params=params, headers=headers)
        resp.raise_for_status()
        items = resp.json().get("items", [])
        log.info(f"Fetched {len(items)} jobs for '{query}'")
        return items
