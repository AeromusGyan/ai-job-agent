import json
from datetime import datetime
from pathlib import Path
from typing import Any
from playwright.sync_api import sync_playwright
from sqlalchemy.orm import Session
from agents.resume_agent import resume_agent
from agents.sheets_agent import sheets_agent
from agents.verification_agent import verification_agent
from config.settings import settings
from core.database import ApplicationAttempt, AuditLog, Job
from core.logger import setup_logger, write_audit_event

logger = setup_logger("application_agent")


class ApplicationAgent:
    """Agent 4: Navigates application workflows with strict approval & anti-bot rules."""

    def prepare_application(self, db: Session, job_id: int, mode: str | None = None) -> dict[str, Any]:
        """Validate job, check duplicates, inspect page, and stage or submit per mode."""
        mode = mode or settings.APPLICATION_MODE
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"ok": False, "error": f"Job {job_id} not found"}

        if job.status == "Applied":
            return {"ok": False, "error": "Already applied to this job (duplicate prevented)"}

        profile = resume_agent.load_profile()
        resume_path = profile.get("search_preferences", {}).get("resume_files", {}).get("default", "")
        if not resume_path or not Path(resume_path).exists():
            return {"ok": False, "error": f"Resume file not found: {resume_path}"}

        # Standard verified answers from candidate profile (never fabricated)
        comp = profile.get("compensation_and_availability", {})
        verified_answers = {
            "full_name": profile.get("full_name", ""),
            "email": profile.get("email", ""),
            "phone": profile.get("phone", ""),
            "linkedin": profile.get("linkedin", ""),
            "github": profile.get("github", ""),
            "portfolio": profile.get("portfolio", ""),
            "experience_years": str(profile.get("experience", {}).get("industry_years", "")),
            "current_ctc_lpa": str(comp.get("current_ctc_lpa", "")),
            "expected_ctc_lpa": str(comp.get("expected_ctc_lpa", "")),
            "notice_period_days": str(comp.get("notice_period_days", "")),
            "resume_path": resume_path,
        }

        target_url = job.application_url or job.job_url
        page_status = self._inspect_application_page(target_url, job.id)

        if page_status.get("blocked_reason"):
            attempt = ApplicationAttempt(
                job_id=job.id,
                mode=mode,
                status="blocked",
                error_reason=page_status["blocked_reason"],
                screening_answers=json.dumps(verified_answers),
                screenshot_path=page_status.get("screenshot_path", ""),
            )
            db.add(attempt)
            job.notes = f"{job.notes} | {page_status['blocked_reason']}".strip(" |")
            db.commit()
            return {"ok": False, "status": "blocked", "reason": page_status["blocked_reason"]}

        if not page_status.get("active", False):
            attempt = ApplicationAttempt(
                job_id=job.id,
                mode=mode,
                status="failed",
                error_reason=page_status.get("error", "Job posting appears expired or unreachable"),
            )
            db.add(attempt)
            job.status = "Failed"
            db.commit()
            return {"ok": False, "status": "failed", "reason": attempt.error_reason}

        # Approval / Manual mode stops here and awaits user approval
        if mode in ("manual", "approval"):
            job.status = "Pending Approval"
            job.resume_used = Path(resume_path).name
            attempt = ApplicationAttempt(
                job_id=job.id,
                mode=mode,
                status="awaiting_approval",
                screening_answers=json.dumps(verified_answers),
                screenshot_path=page_status.get("screenshot_path", ""),
            )
            db.add(attempt)
            db.add(
                AuditLog(
                    agent_name="application_agent",
                    action="prepare_application",
                    status="pending",
                    message=f"Job {job.id} ({job.company} - {job.title}) staged for {mode} approval",
                )
            )
            db.commit()
            write_audit_event("application_staged", {"job_id": job.id, "mode": mode})
            return {
                "ok": True,
                "status": "awaiting_approval",
                "job_id": job.id,
                "verified_answers": verified_answers,
                "target_url": target_url,
            }

        # Auto mode: enforce minimum score threshold
        if job.match_score < settings.MIN_AUTO_APPLY_SCORE:
            job.status = "Pending Approval"
            db.commit()
            return {
                "ok": False,
                "status": "awaiting_approval",
                "reason": f"Match score {job.match_score} is below MIN_AUTO_APPLY_SCORE ({settings.MIN_AUTO_APPLY_SCORE})",
            }

        return self.submit_approved_application(db, job.id, verified_answers)

    def submit_approved_application(
        self,
        db: Session,
        job_id: int,
        verified_answers: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Fill and submit an approved application via Playwright, then verify confirmation."""
        job = db.query(Job).filter(Job.id == job_id).first()
        if not job:
            return {"ok": False, "error": f"Job {job_id} not found"}
        if job.status == "Applied":
            return {"ok": False, "error": "Already applied"}

        profile = resume_agent.load_profile()
        resume_path = profile.get("search_preferences", {}).get("resume_files", {}).get("default", "")
        answers = verified_answers or {
            "full_name": profile.get("full_name", ""),
            "email": profile.get("email", ""),
            "phone": profile.get("phone", ""),
            "linkedin": profile.get("linkedin", ""),
            "resume_path": resume_path,
        }

        target_url = job.application_url or job.job_url
        state_dir = Path(settings.BROWSER_STATE_DIR)
        state_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = verification_agent.get_screenshot_path(job.id, "submission")

        try:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(state_dir),
                    headless=settings.PLAYWRIGHT_HEADLESS,
                )
                page = context.new_page()
                page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
                page.wait_for_timeout(1500)

                body_text = page.inner_text("body")
                blocked = verification_agent.detect_bot_or_auth_block(page.url, body_text)
                if blocked:
                    page.screenshot(path=screenshot_path)
                    context.close()
                    attempt = ApplicationAttempt(
                        job_id=job.id,
                        mode=settings.APPLICATION_MODE,
                        status="blocked",
                        error_reason=blocked,
                        screenshot_path=screenshot_path,
                    )
                    db.add(attempt)
                    db.commit()
                    return {"ok": False, "status": "blocked", "reason": blocked}

                # Best-effort standard Greenhouse/Lever/Ashby field fill
                self._fill_common_fields(page, answers)
                page.screenshot(path=screenshot_path)

                # Look for explicit Submit button; if not found or verification fails, do NOT mark Applied
                submit_btn = page.locator("button[type='submit'], input[type='submit']").first
                if submit_btn.count() > 0:
                    submit_btn.click()
                    page.wait_for_timeout(3000)

                final_url = page.url
                final_text = page.inner_text("body")
                page.screenshot(path=screenshot_path)
                context.close()

            ver = verification_agent.verify_submission(final_url, final_text)
            if ver["verified"]:
                job.status = "Applied"
                job.applied_date = datetime.now().strftime("%Y-%m-%d")
                job.resume_used = Path(resume_path).name
                job.synced_to_sheets = False
                attempt = ApplicationAttempt(
                    job_id=job.id,
                    mode=settings.APPLICATION_MODE,
                    status="verified",
                    verification_evidence=ver["evidence"],
                    screening_answers=json.dumps(answers),
                    screenshot_path=screenshot_path,
                )
                db.add(attempt)
                db.commit()
                sheets_agent.sync_unsynced_jobs_to_sheet(db)
                write_audit_event("application_verified", {"job_id": job.id, "evidence": ver["evidence"]})
                return {"ok": True, "status": "verified", "evidence": ver["evidence"]}

            # Not verified -> do not mark Applied!
            attempt = ApplicationAttempt(
                job_id=job.id,
                mode=settings.APPLICATION_MODE,
                status="failed",
                error_reason=f"Submission not verified: {ver['evidence']}",
                screenshot_path=screenshot_path,
            )
            db.add(attempt)
            job.status = "Failed"
            db.commit()
            return {"ok": False, "status": "failed", "reason": attempt.error_reason}
        except Exception as exc:
            logger.error("Application error for job %s: %s", job.id, exc)
            attempt = ApplicationAttempt(
                job_id=job.id,
                mode=settings.APPLICATION_MODE,
                status="failed",
                error_reason=str(exc),
            )
            db.add(attempt)
            job.status = "Failed"
            db.commit()
            return {"ok": False, "status": "failed", "reason": str(exc)}

    def _inspect_application_page(self, url: str, job_id: int) -> dict[str, Any]:
        state_dir = Path(settings.BROWSER_STATE_DIR)
        state_dir.mkdir(parents=True, exist_ok=True)
        screenshot_path = verification_agent.get_screenshot_path(job_id, "inspect")
        try:
            with sync_playwright() as p:
                context = p.chromium.launch_persistent_context(
                    user_data_dir=str(state_dir),
                    headless=True,
                )
                page = context.new_page()
                resp = page.goto(url, wait_until="domcontentloaded", timeout=25000)
                status_code = resp.status if resp else 0
                body_text = page.inner_text("body")
                blocked = verification_agent.detect_bot_or_auth_block(page.url, body_text)
                page.screenshot(path=screenshot_path)
                context.close()

            if status_code >= 400 or "job not found" in body_text.lower() or "no longer accepting" in body_text.lower():
                return {"active": False, "error": f"Posting inactive or HTTP {status_code}"}
            return {
                "active": True,
                "blocked_reason": blocked,
                "screenshot_path": screenshot_path,
            }
        except Exception as exc:
            return {"active": False, "error": str(exc)}

    def _fill_common_fields(self, page, answers: dict[str, Any]) -> None:
        name_parts = answers.get("full_name", "").split(" ", 1)
        first_name = name_parts[0] if name_parts else ""
        last_name = name_parts[1] if len(name_parts) > 1 else ""

        field_map = [
            ("input[name*='first_name' i], input[id*='first_name' i]", first_name),
            ("input[name*='last_name' i], input[id*='last_name' i]", last_name),
            ("input[type='email'], input[name*='email' i]", answers.get("email", "")),
            ("input[type='tel'], input[name*='phone' i]", answers.get("phone", "")),
            ("input[name*='linkedin' i], input[id*='linkedin' i]", answers.get("linkedin", "")),
        ]
        for selector, val in field_map:
            if not val:
                continue
            loc = page.locator(selector).first
            if loc.count() > 0 and loc.is_visible():
                try:
                    loc.fill(val)
                except Exception:
                    pass

        resume_path = answers.get("resume_path", "")
        if resume_path and Path(resume_path).exists():
            file_input = page.locator("input[type='file']").first
            if file_input.count() > 0:
                try:
                    file_input.set_input_files(resume_path)
                except Exception:
                    pass


application_agent = ApplicationAgent()
