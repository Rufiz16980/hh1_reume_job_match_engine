"""
hh_client.py
-------------
Low-level client for interacting with the HH.ru public API.
This module handles:
- HTTP requests
- Pagination
- Retry logic
- Basic error handling and logging

It returns raw JSON responses (dicts/lists) to be processed
by higher-level modules such as normalizer.py.
"""

# import time
# import requests
import asyncio
import httpx
from typing import List, Dict, Optional
from .config import (
    BASE_URL,
    DEFAULT_AREA,
    DEFAULT_PER_PAGE,
    DEFAULT_TIMEOUT,
    MAX_PAGES,
    USER_AGENT,
    MAX_RETRIES,
    RETRY_BACKOFF,
    LOG_REQUESTS,
    LOG_FILE,
)
from .schemas import RawHHItem


def _log(message: str):
    """Simple file logger for debugging requests."""
    if LOG_REQUESTS:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"[hh_client] {message}\n")


async def _make_request_async(url: str, params: Optional[Dict] = None) -> Optional[Dict]:
    headers = {"User-Agent": USER_AGENT}
    last_error = None

    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT, headers=headers) as client:
        for attempt in range(1, MAX_RETRIES + 1):
            try:
                response = await client.get(url, params=params)
                response.raise_for_status()
                _log(f"SUCCESS [{attempt}/{MAX_RETRIES}] → {url} params={params}")
                return response.json()
            except httpx.RequestError as e:
                last_error = str(e)
                _log(f"FAILED [{attempt}/{MAX_RETRIES}] → {url} | Error: {e}")
                if attempt < MAX_RETRIES:
                    await asyncio.sleep(RETRY_BACKOFF * attempt)
                else:
                    _log(f"GAVE UP after {MAX_RETRIES} attempts → {url}")
    return None

async def fetch_jobs_async(query: str, area: int = DEFAULT_AREA, per_page: int = DEFAULT_PER_PAGE) -> List[RawHHItem]:
    all_items: List[RawHHItem] = []
    url = f"{BASE_URL}/vacancies"

    async def fetch_page(page: int):
        params = {"text": query, "area": area, "per_page": per_page, "page": page}
        data = await _make_request_async(url, params)
        if not data:
            return []
        return data.get("items", [])

    # Limit parallel requests to avoid API bans
    pages = range(MAX_PAGES)
    tasks = [fetch_page(p) for p in pages]
    results = await asyncio.gather(*tasks)

    for items in results:
        all_items.extend(items)
        if len(items) < per_page:
            break

    _log(f"Fetched {len(all_items)} items for query '{query}'")
    return all_items


async def fetch_vacancy_detail_async(vacancy_id: str) -> Optional[RawHHItem]:
    url = f"{BASE_URL}/vacancies/{vacancy_id}"
    data = await _make_request_async(url)
    if not data:
        _log(f"No data returned for vacancy {vacancy_id}")
    return data

def fetch_jobs(*args, **kwargs):
    """Sync wrapper for backward compatibility"""
    return asyncio.run(fetch_jobs_async(*args, **kwargs))

def fetch_vacancy_detail(*args, **kwargs):
    """Sync wrapper for backward compatibility"""
    return asyncio.run(fetch_vacancy_detail_async(*args, **kwargs))
