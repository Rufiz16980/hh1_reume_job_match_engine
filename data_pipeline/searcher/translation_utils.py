"""
translation_utils.py
--------------------
Utility functions for cleaning, detecting language,
and translating HH.ru vacancy text to English.

Adds:
- Async HTTP translation (aiohttp)
- Batch translation with dedup & caching
- Concurrency control (Semaphore)
- Smarter chunking
- Language detection reuse

Backwards-compatible:
- clean_html(text)
- is_english(text)
- translate_to_english(text)  # sync wrapper preserved
"""

import re
import json
import time
import hashlib
import asyncio
from typing import List, Dict, Tuple

import aiohttp
from langdetect import detect, LangDetectException
from deep_translator import GoogleTranslator

# Config
from .config import (
    ENABLE_TRANSLATION,
    TARGET_LANGUAGE,
    TRANSLATION_CHUNK_LIMIT,
)

# Redis cache (already in your project)
# cache.get(prefix, payload) -> object | None
# cache.set(prefix, payload, data, ttl) -> None
from app.services import cache

# ───────────────────────────────────────────────────────────────
# Tunables (internal defaults; no external dependency)
# ───────────────────────────────────────────────────────────────
TRANSLATION_CONCURRENCY_LIMIT = 5     # parallel translation requests
TRANSLATION_HTTP_TIMEOUT = 15         # seconds per HTTP request
TRANSLATION_CACHE_PREFIX = "translation"
LANG_CACHE_MAX = 10_000               # in-memory lang detection memo cap

# External free API (simple GET). Replaceable with paid/enterprise later.
# Using MyMemory as async endpoint (fallbacks handled).
MYMEMORY_URL = "https://api.mymemory.translated.net/get"

# Global semaphore for throttling
_sem = asyncio.Semaphore(TRANSLATION_CONCURRENCY_LIMIT)

# Small in-memory caches for this process lifetime
_lang_cache: Dict[str, bool] = {}     # sha256(text) -> is_english bool


# ───────────────────────────────────────────────────────────────
# 🧹 BASIC TEXT CLEANING
# ───────────────────────────────────────────────────────────────

def clean_html(text: str) -> str:
    """Removes HTML tags and trims whitespace."""
    if not text:
        return ""
    cleaned = re.sub(r"<.*?>", "", text)
    return cleaned.strip()


# ───────────────────────────────────────────────────────────────
# 🌐 LANGUAGE DETECTION (with memoization)
# ───────────────────────────────────────────────────────────────

def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def is_english(text: str) -> bool:
    """
    Determines if text is primarily English.
    Returns True if text is too short or detection fails.
    Memoized to avoid repeated detection cost.
    """
    if not text or len(text.strip()) < 10:
        return True

    key = _sha(text)
    cached = _lang_cache.get(key)
    if cached is not None:
        return cached

    try:
        val = (detect(text) == "en")
    except LangDetectException:
        val = True

    # keep cache bounded
    if len(_lang_cache) >= LANG_CACHE_MAX:
        _lang_cache.clear()
    _lang_cache[key] = val
    return val


# ───────────────────────────────────────────────────────────────
# ✂️ SMART CHUNKING FOR LONG TEXTS
# ───────────────────────────────────────────────────────────────

_sentence_splitter = re.compile(r"(?<=[\.\!\?])\s+")

def _chunk_text(text: str, limit: int) -> List[str]:
    """
    Split text into chunks <= limit, preferring sentence boundaries.
    Merges small sentences to reduce number of requests.
    """
    if len(text) <= limit:
        return [text]

    sentences = _sentence_splitter.split(text)
    chunks: List[str] = []
    buf = []

    def flush_buf():
        if buf:
            chunks.append(" ".join(buf).strip())

    curr_len = 0
    for s in sentences:
        s = s.strip()
        if not s:
            continue
        if curr_len + len(s) + 1 <= limit:
            buf.append(s)
            curr_len += len(s) + 1
        else:
            flush_buf()
            buf = [s]
            curr_len = len(s)

    flush_buf()
    # final fallback: ensure each chunk <= limit (hard split if needed)
    final_chunks: List[str] = []
    for ch in chunks:
        if len(ch) <= limit:
            final_chunks.append(ch)
        else:
            # hard slice very long segments
            for i in range(0, len(ch), limit):
                final_chunks.append(ch[i:i+limit])
    return final_chunks


# ───────────────────────────────────────────────────────────────
# 💾 REDIS TRANSLATION CACHE HELPERS
# ───────────────────────────────────────────────────────────────

def _cache_get(text: str) -> str | None:
    payload = {"t": _sha(text)}
    obj = cache.get(TRANSLATION_CACHE_PREFIX, payload)
    if obj is None:
        return None
    # stored as {"result": "..."}
    return obj.get("result")

def _cache_set(text: str, translated: str, ttl: int = 86400) -> None:
    payload = {"t": _sha(text)}
    cache.set(TRANSLATION_CACHE_PREFIX, payload, {"result": translated}, ttl=ttl)


# ───────────────────────────────────────────────────────────────
# 🌍 LOW-LEVEL ASYNC TRANSLATION (HTTP)
# ───────────────────────────────────────────────────────────────

async def _http_translate_async(session: aiohttp.ClientSession, text: str) -> str:
    """
    Translate using a simple public API (MyMemory). Returns best-effort.
    Detects source language explicitly (MyMemory does not support 'auto').
    Falls back to original text if detection or API fails.
    """
    if not text or not text.strip():
        return text

    try:
        # 🧠 Step 1: Detect source safely
        try:
            detected_lang = detect(text)
            if not isinstance(detected_lang, str) or len(detected_lang) != 2:
                detected_lang = "en"
        except LangDetectException:
            detected_lang = "en"

        src_lang = detected_lang.lower()
        tgt_lang = (TARGET_LANGUAGE or "en").lower()

        # 🪩 Step 2: Avoid self-translation
        if src_lang == tgt_lang:
            return text

        params = {"q": text, "langpair": f"{src_lang}|{tgt_lang}"}

        # 🛰 Step 3: Do the API call
        async with _sem:
            async with session.get(MYMEMORY_URL, params=params, timeout=TRANSLATION_HTTP_TIMEOUT) as r:
                data = await r.json()
                out = data.get("responseData", {}).get("translatedText", "")

                # 🧹 Step 4: Validate output — handle weird API messages and quota warnings
                if not isinstance(out, str) or not out.strip():
                    return text
                
                upper_out = out.upper()
                
                # Fallback if the API returned an error or quota message instead of real translation
                if any(
                    phrase in upper_out
                    for phrase in [
                        "INVALID SOURCE",
                        "'AUTO'",
                        "MYMEMORY WARNING",
                        "ERROR",
                        "VISIT HTTPS://MYMEMORY.TRANSLATED.NET",
                    ]
                ):
                    # Don’t cache the warning text — just return original untranslated text
                    return text             
                return out

    except Exception as e:
        print(f"[translation_utils] ⚠️ Async translation failed: {e}")
        return text


    except Exception as e:
        print(f"[translation_utils] ⚠️ Async translation failed: {e}")
        return text



# ───────────────────────────────────────────────────────────────
# 🔁 SINGLE-TEXT ASYNC TRANSLATION WITH CHUNKING & CACHE
# ───────────────────────────────────────────────────────────────

async def _translate_text_async(text: str) -> str:
    """Translate a single text asynchronously with cache & chunking."""
    if not text or not ENABLE_TRANSLATION:
        return text

    # cache check
    cached = _cache_get(text)
    if cached is not None:
        return cached

    # language check (skip English)
    if is_english(text):
        _cache_set(text, text)
        return text

    chunks = _chunk_text(text, TRANSLATION_CHUNK_LIMIT)
    if len(chunks) == 1:
        async with aiohttp.ClientSession() as session:
            translated = await _http_translate_async(session, chunks[0])
        _cache_set(text, translated)
        return translated

    # multi-chunk: translate concurrently but safely
    async with aiohttp.ClientSession() as session:
        tasks = [_http_translate_async(session, ch) for ch in chunks]
        parts = await asyncio.gather(*tasks, return_exceptions=False)
    joined = " ".join(parts)
    _cache_set(text, joined)
    return joined


# ───────────────────────────────────────────────────────────────
# 📦 BATCH ASYNC TRANSLATION WITH DEDUP
# ───────────────────────────────────────────────────────────────

async def translate_batch_async(texts: List[str]) -> List[str]:
    """
    Translate many texts concurrently with:
      - deduplication
      - caching
      - chunking
      - concurrency control
    Returns list aligned with input order.
    """
    if not texts:
        return []

    # Positions for mapping back
    index_map: Dict[str, List[int]] = {}
    for i, t in enumerate(texts):
        if t not in index_map:
            index_map[t] = []
        index_map[t].append(i)

    unique_texts = list(index_map.keys())

    # Early cache & English shortcuts
    results: Dict[str, str] = {}
    to_translate: List[str] = []
    for t in unique_texts:
        if not t or not ENABLE_TRANSLATION:
            results[t] = t
            continue
        cached = _cache_get(t)
        if cached is not None:
            results[t] = cached
            continue
        if is_english(t):
            results[t] = t
            _cache_set(t, t)
            continue
        # needs real translation
        to_translate.append(t)

    # Translate all remaining texts concurrently
    if to_translate:
        # Do them in parallel with per-text chunking
        translated_list = await asyncio.gather(*(_translate_text_async(t) for t in to_translate))
        for src, dst in zip(to_translate, translated_list):
            results[src] = dst

    # Map back to original order
    out = [None] * len(texts)
    for t, idxs in index_map.items():
        val = results.get(t, t)
        for i in idxs:
            out[i] = val
    return out


# ───────────────────────────────────────────────────────────────
# 🔁 SYNC WRAPPER (BACKWARDS COMPATIBLE)
# ───────────────────────────────────────────────────────────────

def translate_to_english(text: str) -> str:
    """
    Synchronous wrapper preserving your original API.
    Behavior:
      1) Cache & English short-circuit
      2) If running inside an event loop, schedule async translation
      3) Else, try async via a temporary loop
      4) On failure, fallback to deep_translator (sync) + cache
    """
    if not text or not ENABLE_TRANSLATION:
        return text

    # cache / english short-circuit
    cached = _cache_get(text)
    if cached is not None:
        return cached
    if is_english(text):
        _cache_set(text, text)
        return text

    # Try async path first (works well even if called from sync contexts)
    try:
        loop = asyncio.get_running_loop()
        # Already running in event loop → cannot use asyncio.run
        # Instead, just schedule a task and return untranslated
        # (since async code should use translate_batch_async instead)
        print("[translation_utils] ⚠️ translate_to_english called inside async context — skipping async run.")
        return text

    except RuntimeError:
        # No running loop — run a temporary one
        try:
            result = asyncio.run(_translate_text_async(text))
            if isinstance(result, str):
                return result
        except Exception:
            pass
    except Exception:
        # event-loop path failed, fall through to sync fallback
        pass

        # Final fallback: deep_translator (synchronous)
    try:
        chunks = _chunk_text(text, TRANSLATION_CHUNK_LIMIT)

        # Detect source dynamically (avoid 'auto' which causes error)
        try:
            detected_lang = detect(text)
            if not isinstance(detected_lang, str) or len(detected_lang) != 2:
                detected_lang = "en"
        except LangDetectException:
            detected_lang = "en"

        src = detected_lang.lower()
        tgt = (TARGET_LANGUAGE or 'en').lower()

        if src == tgt:
            _cache_set(text, text)
            return text

        if len(chunks) == 1:
            translated = GoogleTranslator(source=src, target=tgt).translate(chunks[0])
            if translated:
                _cache_set(text, translated)
                return translated
            return text

        parts = [
            GoogleTranslator(source=src, target=tgt).translate(c)
            for c in chunks
        ]
        joined = " ".join(filter(None, parts))
        _cache_set(text, joined or text)
        return joined or text
    except Exception as e:
        print(f"[translation_utils] ⚠️ Translation failed (fallback {src}->{tgt}): {e}")
        return text


