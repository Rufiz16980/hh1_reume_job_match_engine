import datetime as dt
import os
from typing import Optional
from sqlalchemy.orm import Session
from app.db import models
from fastapi import HTTPException
from app.utils.config import settings

def create_user(db: Session, email: str, password_hash: str) -> models.User:
    user = models.User(email=email, password_hash=password_hash)
    db.add(user); db.commit(); db.refresh(user)
    return user

def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email).first()

def create_session(db: Session, user_id, token: str, expires_at: dt.datetime):
    s = models.Session(user_id=user_id, token=token, expires_at=expires_at)
    db.add(s); db.commit()
    return s

def store_upload(db: Session, user_id, filename, size, mime, sha256, blob):
    up = models.Upload(user_id=user_id, filename=filename, size=size, mime=mime, sha256=sha256, blob=blob)
    db.add(up); db.commit(); db.refresh(up)
    return up

def delete_expired_sessions(db: Session, now: dt.datetime):
    db.query(models.Session).filter(models.Session.expires_at < now).delete()
    db.commit()

def insert_job(db: Session, job: dict):
    rec = models.JobListing(
        external_id=job.get("id"),
        title=job.get("name"),
        employer=(job.get("employer") or {}).get("name"),
        area=(job.get("area") or {}).get("name"),
        salary=job.get("salary"),
        url=job.get("alternate_url"),
    )
    db.merge(rec)
    db.commit()

# app/db/crud.py
def get_uploaded_file_path(resume_id: str, db: Session) -> str:
    """Retrieve the file path for the uploaded resume by its ID."""
    resume_record = db.query(models.Upload).filter(models.Upload.sha256 == resume_id).first()
    if resume_record:
        return resume_record.paths['uploaded_file']
    else:
        # If DB is offline, try to fetch file from local storage
        local_file_path = os.path.join(settings.UPLOADS_DIR, f"{resume_id}.pdf")
        if os.path.exists(local_file_path):
            return local_file_path
        raise HTTPException(status_code=404, detail="Resume not found")

