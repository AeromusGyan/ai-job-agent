from contextlib import asynccontextmanager
import json
from pathlib import Path
from typing import Any, Optional
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy import desc, func
from sqlalchemy.orm import Session
from agents import (
    application_agent,
    discovery_agent,
    followup_agent,
    notification_agent,
    resume_agent,
    run_full_pipeline,
    sheets_agent,
)
from config.settings import BASE_DIR, settings
from core.database import ApplicationAttempt, AuditLog, Job, SessionLocal, TargetCompany, get_db, init_db
from core.logger import setup_logger

logger = setup_logger("api")
scheduler = BackgroundScheduler()


def scheduled_discovery_job() -> None:
    db = SessionLocal()
    try:
        logger.info("Running scheduled discovery & report pipeline")
        run_full_pipeline(db, sync_sheets_first=False, run_discovery=True, max_days=7)
    except Exception as exc:
        logger.error("Scheduled pipeline error: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    scheduler.add_job(scheduled_discovery_job, "interval", hours=12, id="discovery_12h", replace_existing=True)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)


app = FastAPI(title="AI Job Search & Application Agent", version="1.0.0", lifespan=lifespan)
templates = Jinja2Templates(directory=str(BASE_DIR / "app" / "templates"))


class TrackingUpdate(BaseModel):
    status: Optional[str] = None
    recruiter_name: Optional[str] = None
    recruiter_email: Optional[str] = None
    recruiter_contact: Optional[str] = None
    interview_date: Optional[str] = None
    next_follow_up: Optional[str] = None
    notes: Optional[str] = None


class PreferencesUpdate(BaseModel):
    updates: dict[str, Any]


@app.get("/", response_class=HTMLResponse)
def dashboard_page(request: Request):
    return templates.TemplateResponse(request=request, name="dashboard.html", context={"mode": settings.APPLICATION_MODE})


@app.get("/api/health")
def health():
    return {"status": "ok", "mode": settings.APPLICATION_MODE, "llm_provider": settings.LLM_PROVIDER}


@app.get("/api/metrics")
def get_metrics(db: Session = Depends(get_db)):
    total = db.query(Job).count()
    matching = db.query(Job).filter(Job.match_score >= settings.MIN_SHORTLIST_SCORE).count()
    shortlisted = db.query(Job).filter(Job.status == "Shortlisted").count()
    applied = db.query(Job).filter(Job.status == "Applied").count()
    pending_approval = db.query(Job).filter(Job.status == "Pending Approval").count()
    failed = db.query(Job).filter(Job.status == "Failed").count()
    interviews = db.query(Job).filter(Job.status == "Interview").count()
    rejected = db.query(Job).filter(Job.status == "Rejected").count()
    recruiter_responses = db.query(Job).filter(Job.recruiter_name != "").count()
    avg_score = db.query(func.avg(Job.match_score)).scalar() or 0.0
    return {
        "total_discovered": total,
        "matching_profile": matching,
        "shortlisted": shortlisted,
        "applied": applied,
        "pending_approval": pending_approval,
        "failed": failed,
        "interviews": interviews,
        "rejected": rejected,
        "recruiter_responses": recruiter_responses,
        "average_match_score": round(float(avg_score), 1),
        "application_mode": settings.APPLICATION_MODE,
    }


@app.get("/api/jobs")
def list_jobs(
    company: Optional[str] = None,
    title: Optional[str] = None,
    location: Optional[str] = None,
    portal: Optional[str] = None,
    status: Optional[str] = None,
    min_score: Optional[float] = None,
    limit: int = Query(default=100, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(Job)
    if company:
        q = q.filter(Job.company.ilike(f"%{company}%"))
    if title:
        q = q.filter(Job.title.ilike(f"%{title}%"))
    if location:
        q = q.filter(Job.location.ilike(f"%{location}%"))
    if portal:
        q = q.filter(Job.portal.ilike(f"%{portal}%"))
    if status:
        q = q.filter(Job.status == status)
    if min_score is not None:
        q = q.filter(Job.match_score >= min_score)

    jobs = q.order_by(desc(Job.match_score), desc(Job.id)).limit(limit).all()
    return [
        {
            "id": j.id,
            "date_found": j.date_found,
            "company": j.company,
            "company_type": j.company_type,
            "title": j.title,
            "location": j.location,
            "work_mode": j.work_mode,
            "experience_required": j.experience_required,
            "salary_range": j.salary_range,
            "primary_stack": j.primary_stack,
            "portal": j.portal,
            "match_score": j.match_score,
            "match_label": j.match_label,
            "recommendation": j.recommendation,
            "status": j.status,
            "applied_date": j.applied_date,
            "job_url": j.job_url,
            "notes": j.notes,
            "synced_to_sheets": j.synced_to_sheets,
        }
        for j in jobs
    ]


@app.get("/api/profile")
def get_profile():
    return resume_agent.load_profile()


@app.put("/api/profile/preferences")
def update_preferences(body: PreferencesUpdate):
    return resume_agent.update_preferences(body.updates)


@app.post("/api/pipeline/sync-sheets")
def sync_from_sheets(db: Session = Depends(get_db)):
    apps = sheets_agent.import_applications_to_db(db)
    companies = sheets_agent.import_target_companies_to_db(db)
    return {"applications": apps, "target_companies": companies}


@app.post("/api/pipeline/push-sheets")
def push_to_sheets(db: Session = Depends(get_db)):
    return sheets_agent.sync_unsynced_jobs_to_sheet(db)


@app.post("/api/pipeline/discover")
def run_discovery(max_days: int = 15, db: Session = Depends(get_db)):
    return discovery_agent.discover_and_store(db, max_days=max_days)


@app.post("/api/jobs/{job_id}/prepare")
def prepare_job_application(job_id: int, mode: Optional[str] = None, db: Session = Depends(get_db)):
    res = application_agent.prepare_application(db, job_id, mode=mode)
    if not res.get("ok") and res.get("status") not in ("awaiting_approval", "blocked"):
        raise HTTPException(status_code=400, detail=res)
    return res


@app.post("/api/jobs/{job_id}/approve")
def approve_job_application(job_id: int, db: Session = Depends(get_db)):
    return application_agent.submit_approved_application(db, job_id)


@app.patch("/api/jobs/{job_id}/tracking")
def update_job_tracking(job_id: int, body: TrackingUpdate, db: Session = Depends(get_db)):
    res = followup_agent.update_tracking(db, job_id, **body.model_dump())
    if not res.get("ok"):
        raise HTTPException(status_code=404, detail=res)
    return res


@app.get("/api/reports/daily")
def daily_report(db: Session = Depends(get_db)):
    report = notification_agent.build_daily_report(db)
    report["followups_due"] = followup_agent.get_due_followups(db)
    return report


@app.get("/api/audit-logs")
def get_audit_logs(limit: int = 50, db: Session = Depends(get_db)):
    logs = db.query(AuditLog).order_by(desc(AuditLog.id)).limit(limit).all()
    return [
        {
            "id": l.id,
            "agent_name": l.agent_name,
            "action": l.action,
            "status": l.status,
            "message": l.message,
            "created_at": l.created_at.isoformat() if l.created_at else "",
        }
        for l in logs
    ]
