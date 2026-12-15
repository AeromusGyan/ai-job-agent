from datetime import datetime, timedelta
from typing import Any
from sqlalchemy.orm import Session
from core.database import Job


class FollowUpAgent:
    """Agent 8: Tracks recruiter responses, interview schedules, and follow-up reminders."""

    def get_due_followups(self, db: Session, days_since_apply: int = 5) -> list[dict[str, Any]]:
        cutoff = (datetime.now() - timedelta(days=days_since_apply)).strftime("%Y-%m-%d")
        applied_jobs = db.query(Job).filter(Job.status == "Applied").all()
        due: list[dict[str, Any]] = []
        for j in applied_jobs:
            if j.next_follow_up and j.next_follow_up <= datetime.now().strftime("%Y-%m-%d"):
                due.append(self._serialize(j, "Scheduled follow-up due"))
            elif j.applied_date and j.applied_date <= cutoff and not j.interview_date:
                due.append(self._serialize(j, f"Applied >= {days_since_apply} days ago with no response"))
        return due

    def update_tracking(
        self,
        db: Session,
        job_id: int,
        status: str | None = None,
        recruiter_name: str | None = None,
        recruiter_email: str | None = None,
        recruiter_contact: str | None = None,
        interview_date: str | None = None,
        next_follow_up: str | None = None,
        notes: str | None = None,
    ) -> dict[str, Any]:
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"ok": False, "error": f"Job {job_id} not found"}
        if status is not None:
            job.status = status
        if recruiter_name is not None:
            job.recruiter_name = recruiter_name
        if recruiter_email is not None:
            job.recruiter_email = recruiter_email
        if recruiter_contact is not None:
            job.recruiter_contact = recruiter_contact
        if interview_date is not None:
            job.interview_date = interview_date
        if next_follow_up is not None:
            job.next_follow_up = next_follow_up
        if notes is not None:
            job.notes = notes
        db.commit()
        return {"ok": True, "job_id": job.id, "status": job.status}

    @staticmethod
    def _serialize(j: Job, reason: str) -> dict[str, Any]:
        return {
            "id": j.id,
            "company": j.company,
            "title": j.title,
            "applied_date": j.applied_date,
            "recruiter_name": j.recruiter_name,
            "recruiter_email": j.recruiter_email,
            "next_follow_up": j.next_follow_up,
            "reason": reason,
        }


followup_agent = FollowUpAgent()
