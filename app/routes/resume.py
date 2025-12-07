from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from app.security.file_scan import scan_bytes
from app.services.resume_parser import summarize_blob
from app.db.database import get_db
from app.db import crud
from app.utils.config import settings
from app.services import parser_service  
from app.schemas.resume import ParsedResumeResponse
from app.utils.logging import get_logger
import os


log = get_logger(__name__)
router = APIRouter(prefix="/resume", tags=["resume"])


# ----------------- Helpers -----------------
def _ext_ok(name: str) -> bool:
    _, ext = os.path.splitext(name.lower())
    return ext in settings.ALLOWED_EXTS  # Make sure it includes '.png', '.jpg', '.jpeg'

# ----------------- Upload Endpoint -----------------
@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user_id: str | None = None,
):
    """Upload endpoint: stores the file and basic metadata, plus saves a local copy for offline use."""
    if not _ext_ok(file.filename):
        raise HTTPException(400, "Only .pdf and .docx files are allowed")

    blob = await file.read()
    mb = len(blob) / (1024 * 1024)
    if mb > settings.MAX_UPLOAD_MB:
        raise HTTPException(400, f"File too large (> {settings.MAX_UPLOAD_MB} MB)")

    scan_bytes(blob)  # antivirus (mocked for now)

    size, mime, sha256 = summarize_blob(blob)

    # ✅ Always save a local copy so pipeline can work without DB
    os.makedirs(settings.UPLOADS_DIR, exist_ok=True)
    _, ext = os.path.splitext(file.filename.lower())
    local_path = os.path.join(settings.UPLOADS_DIR, f"{sha256}{ext or ''}")
    try:
        with open(local_path, "wb") as f:
            f.write(blob)
    except Exception:
        # Not fatal; we still return resume_id if DB works
        pass

    # Best-effort DB write (will be skipped if DB offline)
    resume_id = sha256  # Use sha256 as resume_id if DB is offline
    try:
        rec = crud.store_upload(db, user_id or None, file.filename, size, mime, sha256, blob)
        resume_id = str(rec.id)
    except Exception as e:
        # Non-fatal: DB offline
        from app.utils.logging import get_logger
        get_logger(__name__).warning(f"[UPLOAD] DB store skipped: {e}")

    return {
        "status": "success",
        "resume_id": resume_id,  # Return the sha256 as resume_id if DB is offline
        "sha256": sha256,
        "mime": mime,
        "size": size,
        "paths": {"uploaded_file": local_path},  # ✅ where the original was saved
    }


# ----------------- Parse by FILE -----------------
@router.post("/parse/file", response_model=ParsedResumeResponse)
async def parse_resume_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """Parse a newly uploaded resume file."""
    log.info(f"Parsing uploaded file: {file.filename}")
    file_bytes = await file.read()

    try:
        response = parser_service.parse_resume_file(file_bytes, filename=file.filename)
        log.info(f"Parsing completed successfully for: {file.filename}")
        return response
    except Exception as e:
        log.error(f"Error during resume parsing: {e}")
        raise HTTPException(status_code=500, detail="Error occurred during resume parsing")


# ----------------- Parse by RESUME_ID -----------------
@router.post("/parse/id", response_model=ParsedResumeResponse)
async def parse_resume_by_id(
    resume_id: str,
    db: Session = Depends(get_db)
):
    """Parse an existing resume by its ID (from DB or local copy)."""
    log.info(f"Processing resume with ID: {resume_id}")

    try:
        # Try from DB
        resume_record = crud.get_uploaded_file_path(resume_id, db)
        log.info(f"File path fetched from DB: {resume_record}")
        with open(resume_record, 'rb') as f:
            file_bytes = f.read()
        source_name = os.path.basename(resume_record)
        log.info(f"File read successfully from DB path: {resume_record}")

    except Exception as e:
        log.warning(f"DB fetch failed: {e}")
        # Fallback to local copy
        local_file_path_png = os.path.join(settings.UPLOADS_DIR, f"{resume_id}.png")
        local_file_path_jpg = os.path.join(settings.UPLOADS_DIR, f"{resume_id}.jpg")
        local_file_path_jpeg = os.path.join(settings.UPLOADS_DIR, f"{resume_id}.jpeg")
        local_file_path_pdf = os.path.join(settings.UPLOADS_DIR, f"{resume_id}.pdf")
        local_file_path_docx = os.path.join(settings.UPLOADS_DIR, f"{resume_id}.docx")  

        # Check for the PNG, JPG, JPEG, PDF, DOCX files in order
        if os.path.exists(local_file_path_png):
            local_file_path = local_file_path_png
        elif os.path.exists(local_file_path_jpg):
            local_file_path = local_file_path_jpg
        elif os.path.exists(local_file_path_jpeg):
            local_file_path = local_file_path_jpeg
        elif os.path.exists(local_file_path_pdf):
            local_file_path = local_file_path_pdf
        elif os.path.exists(local_file_path_docx):
            local_file_path = local_file_path_docx
        else:
            raise HTTPException(404, "Resume file not found locally or in DB")
        
        # Now open the file and parse it
        with open(local_file_path, 'rb') as f:
            file_bytes = f.read()
        
        source_name = os.path.basename(local_file_path)
        log.info(f"File read successfully from local storage: {local_file_path}")
        
    try:
        response = parser_service.parse_resume_file(file_bytes, filename=source_name)
        log.info(f"Parsing completed successfully for ID: {resume_id}")
        return response
    except Exception as e:
        log.error(f"Error during parsing for ID={resume_id}: {e}")
        raise HTTPException(500, detail="Error occurred during resume parsing")