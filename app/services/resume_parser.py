import hashlib, magic  # pip install python-magic-bin (Windows) / python-magic
from typing import Tuple
from app.utils.logging import get_logger
log = get_logger(__name__)


def summarize_blob(blob: bytes) -> Tuple[int, str, str]:
    size = len(blob)
    mime = magic.from_buffer(blob, mime=True)
    sha256 = hashlib.sha256(blob).hexdigest()
    log.debug(f"[RESUME_PARSER] size={size} mime={mime} sha256={sha256}")
    return size, mime, sha256
