import uuid, datetime as dt
from sqlalchemy import Column, String, DateTime, LargeBinary, ForeignKey, Integer, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.db.database import Base

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)

class Session(Base):
    __tablename__ = "sessions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    token = Column(String, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    user = relationship("User")

class Upload(Base):
    __tablename__ = "uploads"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    filename = Column(String, nullable=False)
    size = Column(Integer, nullable=False)
    mime = Column(String, nullable=False)
    sha256 = Column(String, nullable=False)
    blob = Column(LargeBinary, nullable=False)
    created_at = Column(DateTime, default=dt.datetime.utcnow, nullable=False)

class JobListing(Base):
    __tablename__ = "job_listings"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_id = Column(String, unique=True, index=True)
    title = Column(String)
    employer = Column(String)
    area = Column(String)
    salary = Column(JSON, nullable=True)
    url = Column(String)
    created_at = Column(DateTime, default=dt.datetime.utcnow)
