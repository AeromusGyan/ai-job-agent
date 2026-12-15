from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application Mode
    APPLICATION_MODE: Literal["manual", "approval", "auto"] = "approval"
    MIN_AUTO_APPLY_SCORE: int = 80
    MIN_SHORTLIST_SCORE: int = 70

    # LLM Provider
    LLM_PROVIDER: Literal["gemini", "openai", "ollama", "heuristic"] = "gemini"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.1"

    # Google Sheets
    GOOGLE_SHEET_ID: str = "1YpioaQjwx3As4iOJhMEzo_Jl6GcincnVpJIRkqybLjM"
    GOOGLE_CREDENTIALS_PATH: str = ""
    USE_GSHEETS_CLI_FALLBACK: bool = True

    # Database
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'data' / 'job_agent.db').as_posix()}"

    # Browser Automation
    PLAYWRIGHT_HEADLESS: bool = False
    BROWSER_STATE_DIR: str = str(BASE_DIR / "data" / "browser_sessions")

    # Notifications
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    NOTIFY_EMAIL_TO: str = ""

    # Dashboard
    DASHBOARD_HOST: str = "127.0.0.1"
    DASHBOARD_PORT: int = 8000

    # Paths
    CANDIDATE_PROFILE_PATH: str = str(BASE_DIR / "data" / "candidate_profile.json")
    LOG_DIR: str = str(BASE_DIR / "logs")


settings = Settings()
