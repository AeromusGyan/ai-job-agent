---
name: job-search-agent
description: >-
  End-to-end AI Job Search, Priority-Stack Matching, Tailored LaTeX/PDF Resume
  & Cover Letter Generation, Approval-Gated Application, LinkedIn Profile/Connections/Job
  Outreach, Naukri All-Channel Apply (Search, Recommended, Pro Nvites, Neo Pro
  Agent) & Profile Boost, Cutshort Apply & Message Reply, Wellfound Startup
  Apply, Indeed, Greenhouse/Lever/Ashby, JD Skills-Gap Tracking, Google Sheets
  Sync, and Telegram Reporting workflow for Gyan Prakash.
---

# Job Search & Application Agent Skill

## 1. Workspace, Artifacts & Source of Truth

- **Project Root**: Current repository root (`d:\Jobs-Apply`, or whichever root contains `data/candidate_profile.json`). Never hardcode machine-specific paths.
- **Source of Truth**:
  - **Profile & Preferences**: `data/candidate_profile.json`
  - **Master LaTeX Resume & Default PDF**: `main.tex` and `Gyan_Prakash_Resume_v5.pdf`
  - **Tailored Resume Variants** (`resumes/`):
    - *Priority #1 (Angular + Node.js/NestJS + Spring Boot + MySQL/PostgreSQL)*: `resumes/Gyan_Prakash_FullStack_Angular_Node_SpringBoot.tex` & `.pdf`
    - *Priority #2 (Full Stack + AI / RAG / Agentic AI)*: `resumes/Gyan_Prakash_FullStack_AI_RAG.tex` & `.pdf`
  - **Cover Letters & Outreach Pitches** (`cover_letters/`):
    - `cover_letters/CoverLetter_FullStack_Angular_Node_SpringBoot.txt`
    - `cover_letters/CoverLetter_FullStack_AI_RAG.txt`
  - **Local Database & CSV Fallbacks**: `data/job_agent.db` (SQLite), `Skills_and_Learning.csv`, `Applications_Pending_Sync.csv`
  - **Google Sheet ID**: `1YpioaQjwx3As4iOJhMEzo_Jl6GcincnVpJIRkqybLjM`
    - `Applications` (14 columns)
    - `Target_Companies` (10 columns)
    - `Strategy_and_Profile` (3 columns)
    - `Networking` (8 columns)
    - `Skills_and_Learning` (7 columns)
- **Reference Playbooks**:
  - [portal-playbooks.md](references/portal-playbooks.md) — Complete playbooks for Naukri (Search, Recommended, Pro Nvites, Neo Pro Agent, Profile Boost), LinkedIn (Easy Apply, Profile, Connections, Recruiter Outreach), Cutshort (Apply + Message Replies), Wellfound, Instahyre, Indeed, Greenhouse/Lever/Ashby, and `gsheets` CLI.
  - [profile-and-tailoring.md](references/profile-and-tailoring.md) — Verified candidate ground truth, 12+ LPA positioning, LinkedIn/Naukri/Wellfound profile hygiene checklist, `.tex` → `.pdf` tailoring, and JD skills-gap rubric.

---

## 2. Strict Truthfulness, Hygiene & Safety Rules

1. **Never fabricate** experience, skills, CTC, dates, or qualifications. Use verified values from `data/candidate_profile.json`:
   - Experience: `3.75` (`3.5+`) years industry / `4.5+` years hands-on
   - Compensation: Current CTC `5.5 LPA` | Expected CTC `12 LPA` (Target band `10–14 LPA`)
   - Notice Period: `30 days` (negotiable / early buyout if applicable)
2. **Enforce Timeline Hygiene**: Keep `Getege EdTech Pvt. Ltd.` labeled `(Part-time / Remote)` when overlapping with `Elite Mindz Pvt. Ltd.` (`March 2025 – Present`) so HR/BGV checks do not flag concurrent full-time employment.
3. **Never apply twice** to the same job. Always deduplicate by normalized URL and `(company, title)` against `data/job_agent.db`, `Applications_Pending_Sync.csv`, and the Google Sheet `Applications` tab before opening or submitting.
4. **Never bypass CAPTCHA, reCAPTCHA, Cloudflare Turnstile, MFA/OTP, or bot checks.** Stop immediately on that tab, mark `Pending CAPTCHA / OTP` or `Blocked / Needs Manual`, notify the user (and send a Telegram alert if needed), and let the user resolve it in the browser pane.
5. **Never mark `Applied` without verified confirmation** (e.g., `/confirmation`, `/myapply/saveApply`, `View conversation`, `"Your application was sent"`, `"Application submitted"`, Wellfound applied confirmation, or Applied counter increment).
6. **Respect Approval Mode & Smart Filtering**:
   - When `APPLICATION_MODE=approval`, present newly discovered shortlists (`>= 70`) for confirmation unless the user already approved the batch.
   - Skip incompatible shifts (US-shift contractual) or clear seniority mismatches (`7–10+ YOE`), and stop on unverified mandatory screening questions (`0 yrs` required tools or exact Last Working Day when currently employed).
   - **PAN Number Screening**: When a legitimate employer/portal screening form (e.g., Naukri / MNC vendor form) requires PAN number for candidate deduplication, read `CANDIDATE_PAN` from `.env` (never commit `.env` or hardcode PAN in tracked git files).

---

## 3. Priority Stack & Resume / Cover Letter Selection

1. **Priority #1 (Primary Target)**: **Angular (10–18+, TypeScript, RxJS, NgRx/NgXS)** frontend + **Node.js / NestJS / Express** and/or **Java Spring Boot** backend + **MySQL / PostgreSQL**.
   - Use `resumes/Gyan_Prakash_FullStack_Angular_Node_SpringBoot.pdf` and `cover_letters/CoverLetter_FullStack_Angular_Node_SpringBoot.txt`.
2. **Priority #2 (Mandatory Alongside)**: **Full Stack + AI / Agentic AI / RAG / MCP / LLM integrations** (OpenAI, Gemini) and **React.js / Next.js**.
   - Use `resumes/Gyan_Prakash_FullStack_AI_RAG.pdf` and `cover_letters/CoverLetter_FullStack_AI_RAG.txt`.
3. **General / Multi-Stack ATS Default**: `Gyan_Prakash_Resume_v5.pdf` (from `main.tex`).

---

## 4. End-to-End Execution Workflow

### Step A: Sync & Deduplicate Existing Data
1. Initialize `data/job_agent.db` (`core.database.init_db()`).
2. Pull existing rows from Google Sheets (`Applications`, `Target_Companies`, `Networking`) so already-applied roles and already-contacted recruiters are excluded.

### Step B: Profile Improvements & Recency Boost
Before applying on any authenticated portal, verify profile health:
- **Naukri**: Refresh profile daily (ideally before 9:30 AM IST) for recency boost; keep Headline `Full Stack Software Engineer | Angular 18+ • Node.js • NestJS • Java Spring Boot • MySQL • PostgreSQL | AWS | 30 Days Notice`, Key Skills, `30 days` notice, and `12 LPA` target current.
- **LinkedIn**: Keep Headline, About, top Skills (`OpenAI API`, `Google Gemini`, `RAG`, `Java Spring Boot`, `TypeScript`, `React.js`, `Apache Kafka`, `Redis`, `AWS`), and `Open to Work` locations (`Delhi NCR`, `Gurugram`, `Noida`, `Bengaluru`, `Pune`, `Hyderabad`, `Chennai`, `Lucknow`, `Chandigarh`, `Remote`) updated; flag any duplicate role entries or date issues.
- **Cutshort & Wellfound & Indeed**: Verify expected CTC (`12 LPA` / USD equivalent on Wellfound), `30 days` notice, target roles/locations, and resume attachment.

### Step C: Discover, Score & Apply Across ALL Channels
1. **API-based ATS Discovery** (Greenhouse, Lever, Ashby):
   ```powershell
   .\.venv\Scripts\python.exe -c "from core.database import SessionLocal; from agents.discovery_agent import discovery_agent; db = SessionLocal(); print(discovery_agent.discover_and_store(db)); db.close()"
   ```
2. **Naukri (All 4 Apply Channels)**:
   - **Pro Nvites** (`/mnjuser/inbox`) — highest priority (recruiter invitations).
   - **Naukri Neo Pro / Neo Agent Jobs** (`/job-apply-agent`) — review & submit Neo Pro AI-matched jobs.
   - **Recommended Jobs** (`/mnjuser/recommendedjobs`) — high-fit personalized listings.
   - **Job Search** (`Last 1–3 days`, sorted by Date, `3–5 yrs`, priority queries `"Angular Node.js"`, `"Angular Spring Boot"`, `"Angular MySQL PostgreSQL"`, then `"Full Stack"`, `"React Node.js"`, `"AI RAG"`).
3. **LinkedIn (`Easy Apply` + External Queue)**:
   - Apply via `Easy Apply` (`Past 24h / Past week`, skipping stalled embedded Workday iframes) and queue external links.
4. **Cutshort (Apply + Message Reply)**:
   - Apply via `Cutshort Apply` (`Apply to this job`, verify `View conversation`).
   - **Check & Reply to Messages** (`/profile/conversations` / unread recruiter threads): respond promptly with CTC (`5.5 → 12 LPA`), `30 days` notice, contact details, interview availability, and tailored stack summary.
5. **Wellfound (`https://wellfound.com/jobs`)**:
   - Search India / Remote startup roles (`Full Stack`, `Angular`, `Node.js`, `Spring Boot`, `React`, `AI Engineer`), submit applications with a concise tailored pitch from `cover_letters/`, and verify applied status.
6. **Instahyre, Indeed, Greenhouse, Lever, Ashby & Company Portals**:
   - Follow single-origin upload staging (`browser_sandbox/uploads/`), handle Indeed SmartApply reCAPTCHA & Greenhouse 8-char email OTP pauses cleanly, and log company-site redirects as `External Apply - Queued` to process in dedicated single-origin batches.

### Step D: LinkedIn Connections, Job Outreach & Networking
1. **Making Connections**: Search Technical Recruiters, Talent Acquisition Specialists, Engineering Managers, and Startup Founders at applied or `Target_Companies`. Send **4–6 targeted connection requests** per session (with concise stack + 30-day notice message up to the monthly free custom-note cap, then note-less requests).
2. **Jobs Reach Out / Follow-up**: For accepted connections or recruiters tied to recently applied roles, send a brief, polite outreach message citing the exact role/job ID, core fit (`Angular 18+`, `Node.js/NestJS`, `Spring Boot`, `MySQL/PostgreSQL`, `OpenAI/Gemini`), `30 days` notice, and portfolio (`https://gyanport.netlify.app`).
3. Verify `Pending` / `"Invitation sent"` / `"Message sent"` and log all contacts & outreach status to the `Networking` sheet tab.

### Step E: Continuous JD Skills-Gap & Learning Matrix Update
- Extract required & missing/bonus skills from every JD reviewed (`React/Next.js SSR`, `Kafka/Redis/RabbitMQ`, `Docker/Kubernetes/CI/CD`, `Jasmine/Karma/Jest/JUnit testing`, `OAuth2/JWT/Flyway`, `AWS ECS/Lambda/Terraform`, `Python/FastAPI/LangGraph/MCP`, `Prometheus/Grafana`).
- Update `Skills_and_Learning.csv` and sync new/updated rows to the Google Sheet **`Skills_and_Learning`** tab.

### Step F: Sync Sheets, Fallback & Send Telegram Update
1. Save newly applied, queued, and replied items to `data/job_agent.db`.
2. Sync to Google Sheets (`Applications`, `Networking`, `Skills_and_Learning`, `Strategy_and_Profile`) — append/update narrowly without overwriting history.
3. **Resilience Fallback**: If `gsheets` CLI hits transient DNS/TLS errors, write immediately to `Applications_Pending_Sync.csv` and `Skills_and_Learning.csv`.
4. **Telegram Notification**: Send a concise session/daily update via `agents/notification_agent.py`:
   ```powershell
   .\.venv\Scripts\python.exe -c "from agents.notification_agent import notification_agent; print(notification_agent.send_telegram('<summary>'))"
   ```
   Include: per-portal application counts (Naukri Search / Recommended / NVites / Neo Pro, LinkedIn Jobs + Connections + Outreach, Cutshort Applies + Message Replies, Wellfound, Indeed, Greenhouse/Ashby), recruiter callbacks/interview leads, pending manual CAPTCHA/OTP links, and top JD skill gaps.

---

## 5. FastAPI Dashboard & Tests

- **Start Dashboard**:
  ```powershell
  .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
  ```
- **Run Tests**:
  ```powershell
  .\.venv\Scripts\python.exe -m pytest tests/
  ```
