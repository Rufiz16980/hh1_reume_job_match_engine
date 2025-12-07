# app/services/parser_service.py
from typing import Dict, Any
from fastapi import HTTPException
from app.services import resume_parser  # legacy helper (summarize_blob)
from app.utils.logging import get_logger
from app.utils.config import settings
from data_pipeline.pdf_parser2.api import parse_from_bytes  # This should work for PDFs
from app.utils.logger_kafka import log_event
from data_pipeline.pdf_parser2.reader import ResumeReader  # Import your ResumeReader
import uuid
import os, json

log = get_logger(__name__)

ALLOWED_MIME = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "image/jpeg", "image/png", "image/jpg",  # Allow images as well
}

from tempfile import NamedTemporaryFile

def parse_resume_file(file_bytes: bytes, filename: str | None = None) -> Dict[str, Any]:
    session_id = str(uuid.uuid4())
    log.info(f"[PARSE:{session_id}] Starting resume parse → {filename or 'unnamed file'}")
    
    # Step 1: Summarize the blob (get mime, sha256, etc.)
    size, mime, sha256 = resume_parser.summarize_blob(file_bytes)
    if mime not in ALLOWED_MIME:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {mime}")

    log.info(f"Resume upload accepted size={size} mime={mime} sha256={sha256} "
             f"(heavy_parser={'on' if settings.USE_HEAVY_RESUME_PARSER else 'off'})")

    # Step 2: Prepare parsed file directory
    os.makedirs(settings.PARSED_DIR, exist_ok=True)
    parsed_path = os.path.join(settings.PARSED_DIR, f"{sha256}_parsed.json")

    # Default skeleton (fallback)
    parsed_dict: Dict[str, Any] = {
        "basic_info": {"name": None, "email": None, "phone": None, "address": None, "linkedin": None, "github": None, "additional_links": []},
        "education": [],
        "work_experience": "0",
        "technical_skills": [],
        "soft_skills": [],
        "extracted_text": "",  # Added for images
    }

    # Step 3: Handle file types based on mime type
    if mime == "application/pdf":
        # PDF parsing logic (use the existing parse_from_bytes function)
        log.info(f"[PARSE] Processing PDF file: {filename}")
        try:
            parsed_dict = parse_from_bytes(file_bytes, filename=filename)
        except Exception:
            log.exception("Heavy resume parsing failed for PDF; falling back to skeleton")
    
    elif mime == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
        # DOCX parsing logic
        log.info(f"[PARSE] Processing DOCX file: {filename}")
        # Add your DOCX parsing logic here if needed
    
    elif mime in ["image/jpeg", "image/png", "image/jpg"]:
        # Image parsing logic using OCR (ResumeReader)
        log.info(f"[PARSE] Processing image file (OCR): {filename}")
        
        # Save image temporarily to disk
        with NamedTemporaryFile(delete=False, suffix=".png") as temp_file:
            temp_file.write(file_bytes)  # Write raw bytes to temp file
            temp_file_path = temp_file.name  # Get the path to the temporary file
            
        # Now pass the file path to the reader
        reader = ResumeReader()
        text_lines = reader.read(temp_file_path)
        parsed_dict["extracted_text"] = text_lines  # Add the OCR-extracted text here

    else:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {mime}")

    # Step 4: Save parsed data as JSON file
    try:
        with open(parsed_path, "w", encoding="utf-8") as f:
            json.dump(parsed_dict, f, ensure_ascii=False, indent=2)
        log.info(f"[PARSE] Parsed data saved to {parsed_path}")
    except Exception:
        log.exception(f"Failed to write parsed JSON to {parsed_path}")
    
    # Step 5: Emit Kafka event for analytics
    try:
        log_event(
            "resume_parsed",
            entity_id=sha256,
            metadata={
                "session_id": session_id,
                "filename": filename,
                "mime": mime,
                "size_bytes": size,
                "parsed_path": parsed_path,
                "heavy_parser": settings.USE_HEAVY_RESUME_PARSER
            }
        )
    except Exception as e:
        log.warning(f"[PARSE:{session_id}] ⚠️ Failed to emit Kafka event: {e}")

    return {
        "status": "parsed" if parsed_dict.get("basic_info") else "accepted_partial",
        "meta": {"size": size, "mime": mime, "sha256": sha256},
        "parsed_resume": parsed_dict,
        "paths": {"parsed_json": parsed_path},  # ✅ for downstream pipeline use
    }

