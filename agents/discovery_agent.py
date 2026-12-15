import json
from datetime import datetime, timedelta, timezone
from typing import Any
import httpx
from bs4 import BeautifulSoup
from sqlalchemy.orm import Session
from agents.matching_agent import matching_agent
from agents.resume_agent import resume_agent
from agents.sheets_agent import make_dedupe_key
from core.database import AuditLog, Job
from core.logger import setup_logger, write_audit_event

logger = setup_logger("discovery_agent")

# Curated ATS board slugs (Greenhouse, Lever, Ashby) aligned with India & Remote tech hiring
DEFAULT_GREENHOUSE_BOARDS = [
    "bloomreach", "smartsheet", "lynxanalytics", "enterpret", "particle41",
    "springboard", "poppulo", "legion", "6sense", "addepar", "databricks", "miq",
]
DEFAULT_ASHBY_BOARDS = [
    "levelai", "composio", "outmarket", "buildai", "ai-prise",
]
DEFAULT_LEVER_BOARDS = [
    "atlassian", "postman", "razorpay",
]

ROLE_FILTER_TOKENS = [
    "full stack", "fullstack", "full-stack", "software engineer", "software developer",
    "backend", "frontend", "angular", "node", "java", "spring", "ai engineer",
]


def _is_relevant_location(loc_text: str, preferred_locations: list[str]) -> bool:
    low = (loc_text or "").lower()
    if not low:
        return True
    if "india" in low or "remote" in low:
        return True
    return any(p.lower() in low for p in preferred_locations)


def _is_relevant_role(title: str) -> bool:
    low = (title or "").lower()
    return any(tok in low for tok in ROLE_FILTER_TOKENS)


def _is_fresh(iso_date: str | None, max_days: int = 15) -> bool:
    if not iso_date:
        return True
    try:
        dt = datetime.fromisoformat(iso_date.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt) <= timedelta(days=max_days)
    except Exception:
        return True


class JobDiscoveryAgent:
    """Agent 2: Discovers real, active jobs across Greenhouse, Lever, Ashby, and permitted portals."""

    def __init__(self, timeout: float = 15.0) -> None:
        self.timeout = timeout

    def fetch_greenhouse_board(self, board_slug: str, max_days: int = 15) -> list[dict[str, Any]]:
        url = f"https://boards-api.greenhouse.io/v1/boards/{board_slug}/jobs?content=true"
        results: list[dict[str, Any]] = []
        try:
            resp = httpx.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                logger.info("Greenhouse board %s returned %s", board_slug, resp.status_code)
                return results
            data = resp.json()
            for item in data.get("jobs", []):
                title = item.get("title", "")
                loc = (item.get("location") or {}).get("name", "")
                updated_at = item.get("updated_at", "")
                if not _is_relevant_role(title):
                    continue
                if not _is_fresh(updated_at, max_days=max_days):
                    continue
                raw_html = item.get("content") or ""
                desc = BeautifulSoup(raw_html, "lxml").get_text(" ", strip=True)
                results.append({
                    "company": board_slug.capitalize(),
                    "company_type": "Product / Tech",
                    "title": title,
                    "location": loc,
                    "work_mode": "Remote" if "remote" in loc.lower() else "Hybrid / On-site",
                    "portal": "Greenhouse",
                    "job_url": item.get("absolute_url", ""),
                    "application_url": item.get("absolute_url", ""),
                    "posted_date": updated_at[:10] if updated_at else "",
                    "description": desc,
                })
        except Exception as exc:
            logger.warning("Greenhouse fetch error (%s): %s", board_slug, exc)
        return results

    def fetch_ashby_board(self, board_slug: str, max_days: int = 15) -> list[dict[str, Any]]:
        url = f"https://api.ashbyhq.com/posting-api/job-board/{board_slug}"
        results: list[dict[str, Any]] = []
        try:
            resp = httpx.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                logger.info("Ashby board %s returned %s", board_slug, resp.status_code)
                return results
            data = resp.json()
            for item in data.get("jobs", []):
                title = item.get("title", "")
                loc = item.get("location") or ""
                pub = item.get("publishedAt", "")
                if not _is_relevant_role(title):
                    continue
                if not _is_fresh(pub, max_days=max_days):
                    continue
                desc = item.get("descriptionPlain") or BeautifulSoup(item.get("descriptionHtml", ""), "lxml").get_text(" ", strip=True)
                results.append({
                    "company": board_slug.replace("-", " ").title(),
                    "company_type": "AI / Tech Startup",
                    "title": title,
                    "location": loc,
                    "work_mode": "Remote" if item.get("isRemote") or "remote" in loc.lower() else "Hybrid / On-site",
                    "portal": "Ashby",
                    "job_url": item.get("jobUrl", ""),
                    "application_url": item.get("applyUrl") or item.get("jobUrl", ""),
                    "posted_date": pub[:10] if pub else "",
                    "description": desc,
                })
        except Exception as exc:
            logger.warning("Ashby fetch error (%s): %s", board_slug, exc)
        return results

    def fetch_lever_board(self, board_slug: str, max_days: int = 15) -> list[dict[str, Any]]:
        url = f"https://api.lever.co/v0/postings/{board_slug}?mode=json"
        results: list[dict[str, Any]] = []
        try:
            resp = httpx.get(url, timeout=self.timeout)
            if resp.status_code != 200:
                return results
            for item in resp.json():
                title = item.get("text", "")
                cats = item.get("categories") or {}
                loc = cats.get("location", "")
                created_ms = item.get("createdAt")
                posted_iso = ""
                if created_ms:
                    dt = datetime.fromtimestamp(created_ms / 1000.0, tz=timezone.utc)
                    posted_iso = dt.isoformat()
                    if not _is_fresh(posted_iso, max_days=max_days):
                        continue
                if not _is_relevant_role(title):
                    continue
                desc = item.get("descriptionPlain") or ""
                results.append({
                    "company": board_slug.capitalize(),
                    "company_type": "Product / Tech",
                    "title": title,
                    "location": loc,
                    "work_mode": item.get("workplaceType") or ("Remote" if "remote" in loc.lower() else "Hybrid / On-site"),
                    "portal": "Lever",
                    "job_url": item.get("hostedUrl", ""),
                    "application_url": item.get("applyUrl") or item.get("hostedUrl", ""),
                    "posted_date": posted_iso[:10] if posted_iso else "",
                    "description": desc,
                })
        except Exception as exc:
            logger.warning("Lever fetch error (%s): %s", board_slug, exc)
        return results

    def discover_and_store(
        self,
        db: Session,
        greenhouse_boards: list[str] | None = None,
        ashby_boards: list[str] | None = None,
        lever_boards: list[str] | None = None,
        max_days: int = 15,
        filter_location: bool = True,
    ) -> dict[str, Any]:
        profile = resume_agent.load_profile()
        pref_locs = profile.get("search_preferences", {}).get("preferred_locations", [])

        candidates: list[dict[str, Any]] = []
        for b in (greenhouse_boards or DEFAULT_GREENHOUSE_BOARDS):
            candidates.extend(self.fetch_greenhouse_board(b, max_days=max_days))
        for b in (ashby_boards or DEFAULT_ASHBY_BOARDS):
            candidates.extend(self.fetch_ashby_board(b, max_days=max_days))
        for b in (lever_boards or DEFAULT_LEVER_BOARDS):
            candidates.extend(self.fetch_lever_board(b, max_days=max_days))

        added = 0
        duplicates = 0
        filtered_out = 0

        for item in candidates:
            if filter_location and not _is_relevant_location(item.get("location", ""), pref_locs):
                filtered_out += 1
                continue
            dkey = make_dedupe_key(item.get("job_url", ""), item.get("company", ""), item.get("title", ""))
            if db.query(Job).filter(Job.dedupe_key == dkey).first():
                duplicates += 1
                continue

            scored = matching_agent.score_job(item, profile=profile)
            score = scored["match_score"]
            status = "Shortlisted" if score >= 70 else "Discovered"

            job = Job(
                dedupe_key=dkey,
                company=item["company"],
                company_type=item.get("company_type", ""),
                title=item["title"],
                location=item.get("location", ""),
                work_mode=item.get("work_mode", ""),
                portal=item["portal"],
                job_url=item["job_url"],
                application_url=item.get("application_url", ""),
                posted_date=item.get("posted_date", ""),
                description=item.get("description", ""),
                primary_stack=", ".join(scored.get("matched_skills", [])[:8]),
                required_skills=json.dumps(scored.get("required_skills", [])),
                matched_skills=json.dumps(scored.get("matched_skills", [])),
                missing_skills=json.dumps(scored.get("missing_skills", [])),
                match_score=score,
                match_label=scored["match_label"],
                score_breakdown=json.dumps(scored.get("score_breakdown", {})),
                recommendation=scored["recommendation"],
                status=status,
                notes=scored.get("reasoning", ""),
                synced_to_sheets=False,
            )
            db.add(job)
            added += 1

        db.add(
            AuditLog(
                agent_name="discovery_agent",
                action="discover_and_store",
                status="success",
                message=f"Discovered {len(candidates)} raw jobs -> {added} added, {duplicates} duplicates, {filtered_out} location-filtered",
            )
        )
        db.commit()
        write_audit_event("discovery_run", {"added": added, "duplicates": duplicates, "filtered_out": filtered_out})
        return {
            "raw_fetched": len(candidates),
            "added": added,
            "duplicates": duplicates,
            "filtered_out": filtered_out,
        }


discovery_agent = JobDiscoveryAgent()
