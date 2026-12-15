import json
from pathlib import Path
from typing import Any
from pypdf import PdfReader
from config.settings import settings
from core.logger import setup_logger, write_audit_event

logger = setup_logger("resume_agent")


class ResumeIntelligenceAgent:
    """Agent 1: Maintains and parses the structured candidate profile from resume + preferences."""

    def __init__(self, profile_path: str | None = None) -> None:
        self.profile_path = Path(profile_path or settings.CANDIDATE_PROFILE_PATH)

    def load_profile(self) -> dict[str, Any]:
        if not self.profile_path.exists():
            raise FileNotFoundError(f"Candidate profile not found at {self.profile_path}")
        with self.profile_path.open("r", encoding="utf-8") as f:
            return json.load(f)

    def save_profile(self, profile: dict[str, Any]) -> dict[str, Any]:
        self.profile_path.parent.mkdir(parents=True, exist_ok=True)
        with self.profile_path.open("w", encoding="utf-8") as f:
            json.dump(profile, f, indent=2, ensure_ascii=False)
        write_audit_event("profile_updated", {"path": str(self.profile_path)})
        return profile

    def update_preferences(self, updates: dict[str, Any]) -> dict[str, Any]:
        profile = self.load_profile()
        prefs = profile.setdefault("search_preferences", {})
        for k, v in updates.items():
            if k in ("current_ctc_lpa", "expected_ctc_lpa", "expected_ctc_range_lpa", "notice_period_days"):
                profile.setdefault("compensation_and_availability", {})[k] = v
            else:
                prefs[k] = v
        return self.save_profile(profile)

    def get_all_skills(self, profile: dict[str, Any] | None = None) -> list[str]:
        profile = profile or self.load_profile()
        skills_dict = profile.get("skills", {})
        flat: list[str] = []
        for group in skills_dict.values():
            if isinstance(group, list):
                flat.extend(group)
        return flat

    def extract_pdf_text(self, pdf_path: str) -> str:
        reader = PdfReader(pdf_path)
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages).strip()

    def parse_resume_pdf(self, pdf_path: str) -> dict[str, Any]:
        """Extract raw text from a resume PDF and return metadata without fabricating fields."""
        text = self.extract_pdf_text(pdf_path)
        logger.info("Extracted %d characters from %s", len(text), pdf_path)
        return {
            "source_pdf": pdf_path,
            "char_count": len(text),
            "raw_text_preview": text[:1500],
        }


resume_agent = ResumeIntelligenceAgent()
