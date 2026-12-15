import csv
import hashlib
import io
import json
import subprocess
from datetime import datetime
from typing import Any
from sqlalchemy.orm import Session
from config.settings import settings
from core.database import AuditLog, Job, TargetCompany
from core.logger import setup_logger, write_audit_event

logger = setup_logger("sheets_agent")

# Exact 14-column header of the user's existing Applications tab
APPLICATIONS_HEADERS = [
    "Date Found",
    "Company",
    "Company Type",
    "Role",
    "Primary Stack",
    "Portal / Source",
    "Location",
    "Work Mode",
    "Experience Req",
    "Expected / Listed CTC",
    "Match Score",
    "Application Status",
    "Job URL",
    "Notes / Next Action",
]


def make_dedupe_key(job_url: str, company: str = "", title: str = "") -> str:
    url_norm = (job_url or "").strip().rstrip("/").lower()
    if url_norm and url_norm.startswith("http"):
        return hashlib.sha256(url_norm.encode("utf-8")).hexdigest()[:32]
    combo = f"{company.strip().lower()}|{title.strip().lower()}"
    return hashlib.sha256(combo.encode("utf-8")).hexdigest()[:32]


class GoogleSheetsAgent:
    """Agent 6: Synchronizes Jobs and Target Companies with the existing Google Sheet."""

    def __init__(self, sheet_id: str | None = None) -> None:
        self.sheet_id = sheet_id or settings.GOOGLE_SHEET_ID

    def _get_gspread_client(self):
        if not settings.GOOGLE_CREDENTIALS_PATH:
            return None
        import gspread
        return gspread.service_account(filename=settings.GOOGLE_CREDENTIALS_PATH)

    def _run_gsheets_cli(self, args: list[str]) -> str:
        cmd = ["gsheets", *args]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"gsheets CLI failed ({proc.returncode}): {proc.stderr or proc.stdout}")
        return proc.stdout

    def read_range_tsv(self, range_name: str) -> list[list[str]]:
        client = self._get_gspread_client()
        if client is not None:
            sheet_title, cell_range = range_name.split("!", 1)
            ws = client.open_by_key(self.sheet_id).worksheet(sheet_title)
            return ws.get(cell_range)

        if not settings.USE_GSHEETS_CLI_FALLBACK:
            raise RuntimeError("No Google credentials configured and CLI fallback is disabled.")

        try:
            raw = self._run_gsheets_cli(["readonly", "read", self.sheet_id, range_name])
        except Exception as exc:
            # Fall back to local exported seed TSV if running outside Antigravity CLI auth context
            from config.settings import BASE_DIR
            seed_name = "sheets_applications_seed.tsv" if range_name.startswith("Applications") else "sheets_companies_seed.tsv"
            seed_path = BASE_DIR / "data" / seed_name
            if not seed_path.exists():
                raise exc
            logger.info("Using local seed TSV %s (gsheets CLI auth unavailable in standalone Python)", seed_path)
            raw = seed_path.read_text(encoding="utf-8-sig")

        rows: list[list[str]] = []
        for line in raw.splitlines():
            if not line.strip():
                continue
            rows.append(line.split("\t"))
        return rows

    def append_application_row(self, row: list[str]) -> bool:
        """Append a single 14-column row to Applications tab."""
        safe_row = [(str(c) if c is not None else "").replace("\n", " ").strip() for c in row]
        while len(safe_row) < len(APPLICATIONS_HEADERS):
            safe_row.append("")
        safe_row = safe_row[: len(APPLICATIONS_HEADERS)]

        client = self._get_gspread_client()
        if client is not None:
            ws = client.open_by_key(self.sheet_id).worksheet("Applications")
            ws.append_row(safe_row, value_input_option="USER_ENTERED")
            return True

        if not settings.USE_GSHEETS_CLI_FALLBACK:
            return False

        # Escape commas for gsheets CLI CSV-like row input
        escaped = [c.replace(",", "\\,") for c in safe_row]
        payload = ",".join(escaped)
        self._run_gsheets_cli(["mutate", "append", self.sheet_id, "Applications!A1", payload])
        return True

    def import_applications_to_db(self, db: Session) -> dict[str, int]:
        """Import existing rows from Google Sheets Applications tab into SQLite without duplicates."""
        rows = self.read_range_tsv("Applications!A1:N500")
        if not rows:
            return {"imported": 0, "skipped": 0, "total_sheet_rows": 0}

        headers = rows[0]
        data_rows = rows[1:]
        imported = 0
        skipped = 0

        for r in data_rows:
            padded = r + [""] * (len(headers) - len(r))
            rec = dict(zip(headers, padded))
            company = rec.get("Company", "").strip()
            role = rec.get("Role", "").strip()
            job_url = rec.get("Job URL", "").strip()
            if not company and not role:
                continue

            dkey = make_dedupe_key(job_url, company, role)
            existing = db.query(Job).filter(Job.dedupe_key == dkey).first()
            if existing:
                skipped += 1
                continue

            raw_score = rec.get("Match Score", "").strip()
            numeric_score = _parse_match_score(raw_score)
            status_raw = rec.get("Application Status", "Found - Ready to Apply").strip()
            normalized_status = _normalize_sheet_status(status_raw)

            job = Job(
                dedupe_key=dkey,
                date_found=rec.get("Date Found", datetime.now().strftime("%Y-%m-%d")).strip(),
                company=company,
                company_type=rec.get("Company Type", "").strip(),
                title=role,
                primary_stack=rec.get("Primary Stack", "").strip(),
                portal=rec.get("Portal / Source", "Unknown").strip(),
                location=rec.get("Location", "").strip(),
                work_mode=rec.get("Work Mode", "").strip(),
                experience_required=rec.get("Experience Req", "").strip(),
                salary_range=rec.get("Expected / Listed CTC", "Not Disclosed").strip() or "Not Disclosed",
                match_score=numeric_score,
                match_label=raw_score or _score_to_label(numeric_score),
                status=normalized_status,
                applied_date=rec.get("Date Found", "").strip() if normalized_status == "Applied" else "",
                job_url=job_url or f"https://sheet-import.local/{dkey}",
                notes=rec.get("Notes / Next Action", "").strip(),
                synced_to_sheets=True,
            )
            db.add(job)
            imported += 1

        db.add(
            AuditLog(
                agent_name="sheets_agent",
                action="import_applications",
                status="success",
                message=f"Imported {imported} jobs, skipped {skipped} duplicates",
            )
        )
        db.commit()
        write_audit_event("sheets_import_applications", {"imported": imported, "skipped": skipped})
        return {"imported": imported, "skipped": skipped, "total_sheet_rows": len(data_rows)}

    def import_target_companies_to_db(self, db: Session) -> dict[str, int]:
        rows = self.read_range_tsv("Target_Companies!A1:J300")
        if not rows or len(rows) < 2:
            return {"imported": 0, "skipped": 0}

        headers = rows[0]
        imported = 0
        skipped = 0
        for r in rows[1:]:
            padded = r + [""] * (len(headers) - len(r))
            rec = dict(zip(headers, padded))
            name = rec.get("Company", "").strip()
            if not name:
                continue
            if db.query(TargetCompany).filter(TargetCompany.name == name).first():
                skipped += 1
                continue
            db.add(
                TargetCompany(
                    name=name,
                    category=rec.get("Category", "").strip(),
                    priority_tier=rec.get("Priority Tier", "").strip(),
                    stack=rec.get("Relevant Stack / Domain", "").strip(),
                    locations=rec.get("India Locations", "").strip(),
                    ats_portal=rec.get("Primary Hiring Portal / ATS", "").strip(),
                    careers_url=rec.get("Careers / Job Board URL", "").strip(),
                    target_roles=rec.get("Target Roles", "").strip(),
                    status=rec.get("Outreach / Apply Status", "Pending").strip(),
                )
            )
            imported += 1
        db.commit()
        return {"imported": imported, "skipped": skipped}

    def sync_unsynced_jobs_to_sheet(self, db: Session) -> dict[str, int]:
        """Push newly discovered/applied local jobs that are not yet in Google Sheets."""
        unsynced = db.query(Job).filter(Job.synced_to_sheets == False).all()  # noqa: E712
        if not unsynced:
            return {"pushed": 0, "failed": 0}

        # Fetch existing URLs from sheet to guarantee zero duplicates
        existing_rows = self.read_range_tsv("Applications!M2:M1000")
        existing_urls = {r[0].strip().rstrip("/").lower() for r in existing_rows if r and r[0].strip()}

        pushed = 0
        failed = 0
        for job in unsynced:
            url_norm = (job.job_url or "").strip().rstrip("/").lower()
            if url_norm in existing_urls:
                job.synced_to_sheets = True
                continue
            row = [
                job.date_found or datetime.now().strftime("%Y-%m-%d"),
                job.company,
                job.company_type,
                job.title,
                job.primary_stack,
                job.portal,
                job.location,
                job.work_mode,
                job.experience_required,
                job.salary_range,
                f"{int(round(job.match_score))} ({job.match_label})" if job.match_score else job.match_label,
                f"Applied on {job.portal}" if job.status == "Applied" else job.status,
                job.job_url,
                job.notes,
            ]
            try:
                ok = self.append_application_row(row)
                if ok:
                    job.synced_to_sheets = True
                    existing_urls.add(url_norm)
                    pushed += 1
                else:
                    failed += 1
            except Exception as exc:
                logger.error("Failed to sync job %s to Google Sheets: %s", job.id, exc)
                failed += 1

        db.commit()
        return {"pushed": pushed, "failed": failed}


def _parse_match_score(raw: str) -> float:
    low = raw.lower().strip()
    if not low:
        return 0.0
    # Handle numeric prefixes like "88 (Strong Match)"
    digits = ""
    for ch in low:
        if ch.isdigit() or ch == ".":
            digits += ch
        elif digits:
            break
    if digits:
        try:
            return min(100.0, float(digits))
        except ValueError:
            pass
    if "very high" in low or "excellent" in low:
        return 92.0
    if "high" in low or "strong" in low:
        return 84.0
    if "medium-high" in low or "good" in low:
        return 75.0
    if "medium" in low or "moderate" in low:
        return 65.0
    return 50.0


def _score_to_label(score: float) -> str:
    if score >= 90:
        return "Excellent Match"
    if score >= 80:
        return "Strong Match"
    if score >= 70:
        return "Good Match"
    if score >= 60:
        return "Moderate Match"
    return "Not Recommended"


def _normalize_sheet_status(raw: str) -> str:
    low = raw.lower()
    if "applied" in low:
        return "Applied"
    if "shortlist" in low:
        return "Shortlisted"
    if "interview" in low:
        return "Interview"
    if "reject" in low:
        return "Rejected"
    if "pending" in low:
        return "Pending Approval"
    if "fail" in low:
        return "Failed"
    return "Discovered"


sheets_agent = GoogleSheetsAgent()
