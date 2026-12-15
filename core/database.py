from datetime import datetime, timezone
from pathlib import Path
from typing import Generator
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session
from config.settings import BASE_DIR, settings

(BASE_DIR / "data").mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in settings.DATABASE_URL else {},
    future=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Job(Base):
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    dedupe_key = Column(String(255), unique=True, index=True, nullable=False)
    title = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False, index=True)
    company_type = Column(String(120), default="")
    location = Column(String(255), default="")
    work_mode = Column(String(64), default="")
    experience_required = Column(String(100), default="")
    salary_range = Column(String(120), default="Not Disclosed")
    primary_stack = Column(Text, default="")
    description = Column(Text, default="")
    required_skills = Column(Text, default="[]")  # JSON list
    matched_skills = Column(Text, default="[]")   # JSON list
    missing_skills = Column(Text, default="[]")   # JSON list
    portal = Column(String(100), nullable=False, index=True)
    job_url = Column(String(1024), nullable=False)
    application_url = Column(String(1024), default="")
    posted_date = Column(String(64), default="")
    deadline = Column(String(64), default="")
    date_found = Column(String(32), default=lambda: datetime.now().strftime("%Y-%m-%d"))

    match_score = Column(Float, default=0.0, index=True)
    match_label = Column(String(64), default="")
    score_breakdown = Column(Text, default="{}")  # JSON dict
    recommendation = Column(String(128), default="")

    # Statuses: Discovered | Shortlisted | Pending Approval | Applied | Failed | Rejected | Interview | Closed
    status = Column(String(64), default="Discovered", index=True)
    applied_date = Column(String(32), default="")
    resume_used = Column(String(255), default="")
    recruiter_name = Column(String(255), default="")
    recruiter_email = Column(String(255), default="")
    recruiter_contact = Column(String(255), default="")
    interview_date = Column(String(64), default="")
    next_follow_up = Column(String(64), default="")
    notes = Column(Text, default="")

    synced_to_sheets = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    attempts = relationship("ApplicationAttempt", back_populates="job", cascade="all, delete-orphan")


class ApplicationAttempt(Base):
    __tablename__ = "application_attempts"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(Integer, ForeignKey("jobs.id"), nullable=False, index=True)
    mode = Column(String(32), nullable=False)  # manual | approval | auto
    status = Column(String(64), nullable=False)  # prepared | awaiting_approval | submitted | verified | failed | blocked
    verification_evidence = Column(Text, default="")
    error_reason = Column(Text, default="")
    screening_answers = Column(Text, default="{}")  # JSON dict
    screenshot_path = Column(String(512), default="")
    created_at = Column(DateTime, default=utcnow)

    job = relationship("Job", back_populates="attempts")


class TargetCompany(Base):
    __tablename__ = "target_companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, nullable=False)
    category = Column(String(128), default="")
    priority_tier = Column(String(128), default="")
    stack = Column(Text, default="")
    locations = Column(String(255), default="")
    ats_portal = Column(String(128), default="")
    careers_url = Column(String(512), default="")
    target_roles = Column(Text, default="")
    status = Column(String(64), default="Pending")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    agent_name = Column(String(100), nullable=False)
    action = Column(String(120), nullable=False)
    status = Column(String(32), default="info")
    message = Column(Text, default="")
    payload = Column(Text, default="{}")
    created_at = Column(DateTime, default=utcnow)


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
