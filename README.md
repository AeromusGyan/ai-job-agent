# AI-Powered Agentic Job Search & Application System

A modular, multi-agent job search, matching, approval-gated application, and Google Sheets tracking system built for **Gyan Prakash**.

## Architecture

- **Agent 1 (`agents/resume_agent.py`)**: Resume Intelligence Agent — maintains `data/candidate_profile.json` and parses PDF resumes without fabricating experience or skills.
- **Agent 2 (`agents/discovery_agent.py`)**: Job Discovery Agent — fetches live, fresh postings from Greenhouse, Lever, and Ashby job boards with role, location, and freshness filters.
- **Agent 3 (`agents/matching_agent.py`)**: Job Matching Agent — scores every job (0–100) across 6 weighted dimensions (Technical Skills 30%, Experience 20%, Responsibilities 20%, Designation 10%, Location/Work Mode 10%, Salary 10%) using your configured LLM (`gemini`, `openai`, `ollama`) or deterministic fallback.
- **Agent 4 (`agents/application_agent.py`)**: Application Agent — navigates application workflows via Playwright persistent browser sessions (`data/browser_sessions`) supporting `manual`, `approval` (default), and `auto` modes.
- **Agent 5 (`agents/verification_agent.py`)**: Application Verification Agent — detects CAPTCHA/MFA/bot blocks (stops for manual completion), verifies real confirmation pages, and saves screenshots before marking any job `Applied`.
- **Agent 6 (`agents/sheets_agent.py`)**: Google Sheets Agent — preserves and syncs with your existing `Gyan Prakash - Job Application Tracker` spreadsheet (`Applications` & `Target_Companies` tabs) with URL/title deduplication.
- **Agent 7 (`agents/notification_agent.py`)**: Notification Agent — builds daily summary reports and dispatches via Telegram / SMTP Email / Dashboard.
- **Agent 8 (`agents/followup_agent.py`)**: Follow-up Agent — tracks recruiter responses, interview dates, and follow-up reminders.
- **Orchestrator (`agents/orchestrator.py`)**: LangGraph `StateGraph` connecting Profile -> Sheet Import -> Discovery & Matching -> Sheet Push -> Daily Report.

## Setup

1. Create `.env` from `.env.example`:
   ```powershell
   Copy-Item .env.example .env
   ```
2. Configure your LLM API key (`GEMINI_API_KEY` or `OPENAI_API_KEY`), notification tokens, and `APPLICATION_MODE=approval` in `.env`.
3. Activate the virtual environment and start the FastAPI dashboard:
   ```powershell
   .\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```
4. Open `http://127.0.0.1:8000` in your browser.

## Running App
```powershell
.\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

## Running Tests

```powershell
.\.venv\Scripts\python -m pytest tests/
```

