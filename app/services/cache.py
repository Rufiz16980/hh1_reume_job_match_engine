import json, hashlib, redis
from app.utils.config import settings

_r = redis.from_url(settings.REDIS_URL)

def _k(prefix: str, payload: dict) -> str:
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    return f"{prefix}:{digest}"

def get(prefix: str, payload: dict):
    val = _r.get(_k(prefix, payload))
    return json.loads(val) if val else None

def set(prefix: str, payload: dict, data: dict, ttl: int = 600):
    _r.setex(_k(prefix, payload), ttl, json.dumps(data))
