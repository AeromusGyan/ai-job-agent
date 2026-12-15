---
name: job-search-agent
description: >-
  End-to-end AI Job Search, Matching, Approval-Gated Application, LinkedIn
  Recruiter Networking, Google Sheets Sync, and Telegram Reporting workflow for
  Gyan Prakash. Use whenever asked to find jobs, score JDs, apply on Naukri
  (Direct / Neo Pro / Pro Nvites), Instahyre, Cutshort, LinkedIn, Greenhouse,
  Lever, or Ashby, send recruiter connection requests, or sync the Job Tracker
  Google Sheet.
---

# Job Search & Application Agent Skill

## 1. Core Workspace & Truthfulness Rules

- **Project Root**: `E:\Practice\Jobs` (or current repo root containing `data/candidate_profile.json`).
- **Source of Truth**:
  - Profile & preferences: `data/candidate_profile.json`
  - Resume PDF: `Gyan_Prakash_Resume_v5.pdf` (LaTeX source: `main.tex`)
  - Local Database: `data/job_agent.db` (SQLite)
  - Google Sheet ID: `1YpioaQjwx3As4iOJhMEzo_Jl6GcincnVpJIRkqybLjM`
    - Tabs: `Applications` (14 columns), `Networking` (8 columns), `Target_Companies`, `Strategy_and_Profile`, `Skills_and_Learning`
- **Strict Rules**:
  1. **Never fabricate** experience, skills, CTC, dates, or qualifications. Use only verified values from `data/candidate_profile.json` (4.5+ yrs hands-on / 3.75 yrs industry, Current CTC `5.5 LPA`, Expected CTC `12 LPA`, Notice Period `30 days`).
  2. **Never apply twice** to the same job. Always deduplicate by normalized URL / `(company, title)` against `data/job_agent.db` and the `Applications` sheet before applying.
  3. **Never bypass CAPTCHA, MFA/OTP, Cloudflare Turnstile, or bot protection.** If encountered, mark `Blocked / Needs Manual` and move to the next job.
  4. **Never mark a job as `Applied` without a verified confirmation** (e.g., `/confirmation`, `/myapply/saveApply`, `View conversation`, `"Applied"` badge, or Applied count increment).
  5. **Respect Approval Mode**: When `APPLICATION_MODE=approval`, present newly discovered shortlists (`>= 70`) for user confirmation before mass-applying, unless the user explicitly approves the batch.
  6. **Stop on unverified mandatory screening questions** (e.g., exact Last Working Day when currently employed, or tools with 0 yrs experience).

---

## 2. Standard Execution Workflow

### Step A: Sync & Deduplicate Existing Data
1. Ensure `data/job_agent.db` is initialized (`core.database.init_db()`).
2. Import existing rows from Google Sheets (`Applications` and `Target_Companies`) if not already synced.

### Step B: Discover & Score Jobs
1. **API-based ATS Discovery** (Greenhouse, Lever, Ashby):
   ```powershell
   .\.venv\Scripts\python.exe -c "from core.database import SessionLocal; from agents.discovery_agent import discovery_agent; db = SessionLocal(); print(discovery_agent.discover_and_store(db)); db.close()"
   ```
2. **Authenticated Portal Discovery** (Naukri, LinkedIn, Cutshort, Instahyre):
   - Verify active login in browser tabs (pause and ask user to sign in if logged out).
   - Search fresh postings (Last 24h–3d; or 7d if needed) matching target roles (`Full Stack`, `Angular`, `Node.js`, `Java Spring Boot`, `Backend`, `AI Full Stack`) and target locations (`Delhi NCR`, `Noida`, `Gurugram`, `Bengaluru`, `Pune`, `Hyderabad`, `Remote India`).
   - Score every candidate job via `agents/matching_agent.py` (6-parameter weighted rubric: Skills 30%, Experience 20%, Responsibilities 20%, Designation 10%, Location/Mode 10%, Salary 10%).

### Step C: Apply (Per Portal Best Practices)
- **Naukri**: Check `Naukri Apply`, **Naukri Neo Pro** (`/job-apply-agent`), **Pro Nvites** (`/mnjuser/inbox`), and **Recommended Jobs**. Verify on `/myapply/historypage` or `/myapply/saveApply`.
- **Instahyre**: Filter by `Full Stack` on `/candidate/opportunities/`, click `View job` -> `Apply`, verify `Applied jobs` count increment or confirmation toast.
- **Cutshort**: Use `Cutshort Apply` (`Apply to this job`), verify `"Message sent successfully"` / `"View conversation"`.
- **LinkedIn**: Use `Easy Apply` on verified matches; verify `"Your application was sent"`.

### Step D: LinkedIn Recruiter & EM Networking
- Send up to **4–6 targeted connection requests** per session (without note if free monthly custom-note quota is exhausted) to Technical Recruiters / Talent Acquisition / Engineering Managers at applied or target companies.
- Verify `Pending` / `"Invitation sent"` status before logging.

### Step E: Sync Results & Notify
1. Save all newly applied jobs to `data/job_agent.db` (`status='Applied'`, `applied_date=YYYY-MM-DD`).
2. Append new `Applied` rows to Google Sheets `Applications` tab (preserving all 14 columns) and new LinkedIn connections to `Networking` tab (8 columns) — never overwriting historical rows.
3. Send a concise Telegram summary via `agents.notification_agent.notification_agent.send_telegram(...)`.

---

## 3. FastAPI Dashboard & CLI Reference

- **Start Dashboard**:
  ```powershell
  cd E:\Practice\Jobs
  .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
  ```
- **Run Tests**:
  ```powershell
  .\.venv\Scripts\python.exe -c "import tests.test_core_pipeline as t; t.test_candidate_profile_and_resume_pdf(); t.test_matching_agent_weighted_scoring(); t.test_verification_and_dedupe(); t.test_fastapi_endpoints(); print('ALL PASSED')"
  ```
