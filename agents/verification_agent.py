from pathlib import Path
from typing import Any
from config.settings import BASE_DIR
from core.logger import setup_logger

logger = setup_logger("verification_agent")

CONFIRMATION_URL_TOKENS = ["/confirmation", "/thank-you", "/thanks", "saveapply", "submitted", "success"]
CONFIRMATION_TEXT_TOKENS = [
    "thank you for applying",
    "application has been received",
    "application submitted",
    "successfully applied",
    "we have received your application",
]
BOT_BLOCK_TOKENS = [
    "captcha",
    "recaptcha",
    "hcaptcha",
    "turnstile",
    "verify you are human",
    "cloudflare",
    "access denied",
]


class ApplicationVerificationAgent:
    """Agent 5: Verifies whether a job posting is active, blocked, or confirmed submitted."""

    def __init__(self) -> None:
        self.screenshot_dir = BASE_DIR / "data" / "screenshots"
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)

    def detect_bot_or_auth_block(self, url: str, page_text: str) -> str | None:
        low_text = (page_text or "").lower()
        low_url = (url or "").lower()
        for tok in BOT_BLOCK_TOKENS:
            if tok in low_text or tok in low_url:
                return f"Blocked by anti-bot/security check ({tok}). Manual completion required."
        if "login" in low_url or "signin" in low_url:
            return "Authentication required on portal. Please sign in via persistent browser session."
        return None

    def verify_submission(self, url: str, page_text: str) -> dict[str, Any]:
        low_url = (url or "").lower()
        low_text = (page_text or "").lower()

        url_match = any(tok in low_url for tok in CONFIRMATION_URL_TOKENS)
        text_match = any(tok in low_text for tok in CONFIRMATION_TEXT_TOKENS)

        verified = url_match or text_match
        evidence = []
        if url_match:
            evidence.append(f"URL matched confirmation pattern: {url}")
        if text_match:
            evidence.append("Page text contained application confirmation phrase")

        return {
            "verified": verified,
            "evidence": "; ".join(evidence) if evidence else "No confirmation indicator detected",
        }

    def get_screenshot_path(self, job_id: int, tag: str = "confirm") -> str:
        return str(self.screenshot_dir / f"job_{job_id}_{tag}.png")


verification_agent = ApplicationVerificationAgent()
