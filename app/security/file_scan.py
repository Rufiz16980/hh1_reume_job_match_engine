from app.utils.config import settings
from app.utils.logging import get_logger

log = get_logger("file_scan")

def scan_bytes(data: bytes) -> None:
    """
    If CLAMAV_ENABLED=True, call clamd for real scanning.
    Default: no-op pass-through so dev/test runs anywhere.
    """
    if not settings.CLAMAV_ENABLED:
        log.info("ClamAV disabled; skipping real scan.")
        return

    # Real path (kept short): requires `clamd` service reachable at default socket.
    try:
        import clamd
        cd = clamd.ClamdUnixSocket()
        res = cd.instream(data)
        if not res or "FOUND" in str(res):
            raise ValueError("Malware detected by ClamAV")
    except Exception as e:
        raise RuntimeError(f"ClamAV scan failed: {e}")
