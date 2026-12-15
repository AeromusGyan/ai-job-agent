# CLAUDE.md

This repository is **Gyan Prakash's AI-Powered Job Search & Application Automation System**.

## Project Layout
- `config/settings.py`: Pydantic settings loaded from `.env` (never hardcode secrets).
- `data/candidate_profile.json`: Verified candidate profile (from `Gyan_Prakash_Resume_v5.pdf`, `main.tex`, and tailored variants in `resumes/`).
- `core/database.py`: SQLite (`data/job_agent.db`) models (`Job`, `ApplicationAttempt`, `TargetCompany`, `AuditLog`).
- `agents/`:
  - `resume_agent.py`: Profile & PDF resume parser.
  - `discovery_agent.py`: Greenhouse, Lever, and Ashby job board discovery.
  - `matching_agent.py`: 6-parameter weighted job scoring (LLM + deterministic fallback).
  - `application_agent.py` & `verification_agent.py`: Playwright persistent-session application & confirmation verification.
  - `sheets_agent.py`: Syncs with Google Sheet `1YpioaQjwx3As4iOJhMEzo_Jl6GcincnVpJIRkqybLjM` (`Applications`, `Target_Companies`, `Strategy_and_Profile`, `Networking`, `Skills_and_Learning`).
  - `notification_agent.py`: Daily report & Telegram/SMTP alerts.
  - `followup_agent.py`: Interview & recruiter follow-up tracking.
  - `orchestrator.py`: LangGraph pipeline.
- `app/main.py` & `app/templates/dashboard.html`: FastAPI backend + monitoring UI.
- `resumes/` & `cover_letters/`: Priority-stack tailored LaTeX/PDF resumes (`Angular + Node.js + Spring Boot + MySQL/PostgreSQL` and `Full Stack + AI/RAG`) and cover letters.

## Rules for Claude Code
1. Read `.claude/skills/job-search-agent/SKILL.md` (kept in sync with `.agents/skills/job-search-agent/SKILL.md` and `references/`) whenever asked to search, match, tailor resumes, apply across Naukri (Search / Recommended / Pro Nvites / Neo Pro), LinkedIn (Easy Apply / Profile / Connections / Outreach), Cutshort (Apply / Message Replies), Wellfound, Instahyre, Indeed, or ATS boards, update skills/learning roadmaps, dispatch Telegram updates, or sync Google Sheets.
2. Never fabricate candidate skills, experience, CTC, or notice period.
3. Never bypass CAPTCHAs, MFA, OTP, or bot checks; never mark a job `Applied` without verified confirmation.
4. Always use `.\.venv\Scripts\python.exe` on Windows when running project scripts or tests (if `.venv` exists).
