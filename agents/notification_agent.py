import smtplib
from email.mime.text import MIMEText
from typing import Any
import requests
from sqlalchemy import desc
from sqlalchemy.orm import Session
from config.settings import settings
from core.database import ApplicationAttempt, Job
from core.logger import setup_logger

logger = setup_logger("notification_agent")


class NotificationAgent:
    """Agent 7: Generates daily job search reports and dispatches alerts via Telegram/Email."""

    def build_daily_report(self, db: Session) -> dict[str, Any]:
        total_jobs = db.query(Job).count()
        shortlisted = db.query(Job).filter(Job.status == "Shortlisted").count()
        pending_approval = db.query(Job).filter(Job.status == "Pending Approval").count()
        applied = db.query(Job).filter(Job.status == "Applied").count()
        failed = db.query(Job).filter(Job.status == "Failed").count()
        interviews = db.query(Job).filter(Job.status == "Interview").count()
        rejected = db.query(Job).filter(Job.status == "Rejected").count()

        top_10 = (
            db.query(Job)
            .filter(Job.status.in_(["Discovered", "Shortlisted", "Pending Approval"]))
            .order_by(desc(Job.match_score))
            .limit(10)
            .all()
        )
        failed_attempts = (
            db.query(ApplicationAttempt)
            .filter(ApplicationAttempt.status.in_(["failed", "blocked"]))
            .order_by(desc(ApplicationAttempt.created_at))
            .limit(10)
            .all()
        )
        upcoming_interviews = db.query(Job).filter(Job.interview_date != "").all()

        return {
            "summary": {
                "total_jobs": total_jobs,
                "shortlisted": shortlisted,
                "pending_approval": pending_approval,
                "applied": applied,
                "failed": failed,
                "interviews": interviews,
                "rejected": rejected,
            },
            "top_10_opportunities": [
                {
                    "id": j.id,
                    "company": j.company,
                    "title": j.title,
                    "location": j.location,
                    "portal": j.portal,
                    "match_score": j.match_score,
                    "status": j.status,
                    "job_url": j.job_url,
                }
                for j in top_10
            ],
            "failed_reasons": [
                {"job_id": a.job_id, "status": a.status, "reason": a.error_reason}
                for a in failed_attempts
            ],
            "upcoming_interviews": [
                {"id": j.id, "company": j.company, "title": j.title, "interview_date": j.interview_date}
                for j in upcoming_interviews
            ],
        }

    def format_report_text(self, report: dict[str, Any]) -> str:
        s = report["summary"]
        lines = [
            "Daily Job Agent Report",
            f"Total Jobs: {s['total_jobs']} | Shortlisted: {s['shortlisted']} | Pending Approval: {s['pending_approval']}",
            f"Applied: {s['applied']} | Interviews: {s['interviews']} | Failed: {s['failed']} | Rejected: {s['rejected']}",
            "",
            "Top Matching Opportunities:",
        ]
        for idx, item in enumerate(report["top_10_opportunities"][:5], 1):
            lines.append(f"{idx}. [{item['match_score']}] {item['company']} - {item['title']} ({item['portal']})")
        return "\n".join(lines)

    def send_telegram(self, message: str) -> bool:
        if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
            return False
        url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
        try:
            r = requests.post(url, json={"chat_id": settings.TELEGRAM_CHAT_ID, "text": message}, timeout=20)
            r.raise_for_status()
            return True
        except Exception as exc:
            logger.warning("Telegram notification failed: %s", exc)
            return False

    def send_email(self, subject: str, body: str) -> bool:
        if not settings.SMTP_HOST or not settings.SMTP_USER or not settings.NOTIFY_EMAIL_TO:
            return False
        try:
            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"] = subject
            msg["From"] = settings.SMTP_USER
            msg["To"] = settings.NOTIFY_EMAIL_TO
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT, timeout=15) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            return True
        except Exception as exc:
            logger.warning("Email notification failed: %s", exc)
            return False

    def dispatch_daily_report(self, db: Session) -> dict[str, Any]:
        report = self.build_daily_report(db)
        text = self.format_report_text(report)
        tg = self.send_telegram(text)
        em = self.send_email("Daily Job Search & Application Report", text)
        return {"report": report, "telegram_sent": tg, "email_sent": em}


notification_agent = NotificationAgent()
