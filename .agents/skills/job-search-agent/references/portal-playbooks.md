# Portal-Specific Playbooks & Troubleshooting

## 1. Standard Application Form & Screening Defaults
Use these exact verified values across all portals and outreach replies:
- **Full Name**: `Gyan Prakash`
- **Email**: `codergyanprakash@gmail.com` *(LinkedIn Easy Apply contact dropdown may show verified account email `aeromusgyan@gmail.com`)*
- **Phone**: `+91 79850 79740`
- **Current Location**: `New Delhi, India` | **Willing to Relocate / Hybrid / Remote**: `Yes` (`Delhi NCR, Gurugram, Noida, Bengaluru, Pune, Hyderabad, Chennai, Lucknow, Chandigarh, Remote`)
- **Total Experience**: `4` years (`3.75` / `3.5+` years industry, `4.5+` years hands-on)
- **Stack Experience**: Angular `3.5–4` yrs | Node.js / NestJS `3` yrs | Java / Spring Boot `2.5–3` yrs | MySQL / PostgreSQL `3` yrs | AWS / Docker `2–3` yrs | OpenAI / Gemini APIs `1–2` yrs
- **Current CTC**: `5.5 LPA` (`550000`) | **Expected CTC**: `12 LPA` (`1200000`)
- **Notice Period**: `30 days` (`1 month`)
- **Education**: `Institute of Engineering and Technology, Lucknow (AKTU)` (`Dr. A.P.J. Abdul Kalam Technical University`), `B.Tech in Computer Science & Engineering`, `2020–2024`, CGPA `7.55`
- **Links**: LinkedIn `https://www.linkedin.com/in/gyankaknowledge` | Portfolio `https://gyanport.netlify.app` | GitHub `https://github.com/aeromusgyan`
- **Work Authorization**: Indian citizen, authorized to work in India without sponsorship.
- **PAN Number (if required by legitimate employer/Naukri vendor deduplication)**: Read `CANDIDATE_PAN` from `.env` (kept local & gitignored; never hardcode in tracked files).

---

## 2. Portal Execution Rules

### Naukri (`https://www.naukri.com`) — All 4 Apply Channels & Profile Boost
1. **Profile Improvements & Daily Boost (`/mnjuser/profile`)**:
   - Refresh profile daily (ideally before 9:30 AM IST) by saving Headline/Key Skills so Naukri boosts profile recency to recruiters.
   - Recommended Headline: `Full Stack Software Engineer | Angular 18+ • Node.js • NestJS • Java Spring Boot • MySQL • PostgreSQL | AWS | 30 Days Notice`
   - Ensure Key Skills include `Angular`, `TypeScript`, `Node.js`, `NestJS`, `Java`, `Spring Boot`, `MySQL`, `PostgreSQL`, `Microservices`, `Redis`, `Kafka`, `AWS`, `Docker`, `OpenAI API`, `Gemini API`, `RAG`.
   - Note: `filevalidation.naukri.com` can abort automated PDF uploads (`net::ERR_ABORTED`); if blocked, keep current profile resume and continue applying, flagging manual swap to the user.
2. **Pro Nvites (`/mnjuser/inbox`)**: Check first! Recruiter-invited jobs have the highest interview conversion; review JD match and apply immediately.
3. **Naukri Neo Pro / Neo Agent (`/job-apply-agent`)**: Open Naukri's AI apply agent / Neo Pro queue, review suggested roles against priority stack + CTC (`>= 10 LPA` or undisclosed at strong firms), and confirm/submit matches.
4. **Recommended Jobs (`/mnjuser/recommendedjobs`)**: Filter/scan top matches for Angular + Node.js/Spring Boot + MySQL/PostgreSQL and apply directly.
5. **Job Search**: Filter `Last 1–3 days`, sorted by `Date`, Experience `3–5 yrs`, preferred cities + Remote. Verify `/myapply/saveApply` or `/myapply/historypage`. Record `"Apply on company site"` / external chatbots (e.g., Deloitte portal, Google Forms) as `External Apply - Queued` without leaving `naukri.com` mid-batch. Skip US-shift contractual listings; if a verified Naukri/MNC vendor screening question requests PAN number for candidate deduplication, fill `CANDIDATE_PAN` from `.env`.

### LinkedIn (`https://www.linkedin.com`) — Profile, Jobs, Connections & Outreach
1. **Profile Optimization (`/in/me/`)**:
   - Keep Headline and About updated with Angular 18+, Node.js, NestJS, Java Spring Boot, MySQL/PostgreSQL, AWS/Docker, AI/RAG, and `30 Days Notice`.
   - Experience hygiene: label Getege EdTech `(Part-time / Remote)`, consolidate duplicate role entries (`Elite Mindz`, `Getege`, `Chaffer`), verify project dates (`Mailbaba`), and pin top technical skills above startup/leadership tags.
   - Verify `Open to Work` (`Recruiters only`) includes `Delhi NCR`, `Gurugram`, `Noida`, `Bengaluru`, `Pune`, `Hyderabad`, `Chennai`, `Lucknow`, `Chandigarh`, and `Remote`.
2. **Jobs (`Easy Apply` + External Queue)**:
   - Search `Past 24 hours` / `Past week` + `Easy Apply` for priority stack first, then React/Full Stack/AI.
   - Some Easy Apply forms reuse the pre-uploaded LinkedIn resume (`Gyan_Resume.pdf`) with no custom file `<input>`.
   - Skip stalled embedded multi-page Workday modals (>10s hang) and log URL.
3. **Making Connections (4–6/session)**:
   - Search People for `Technical Recruiter`, `Talent Acquisition`, `Hiring Manager`, `Engineering Manager`, or `Founder` at companies where Gyan applied or listed in `Target_Companies`.
   - Send personalized note (mentioning 3.5+ yrs Full Stack Angular/Node.js/Spring Boot/PostgreSQL + 30 days notice) while custom-note quota remains; once free monthly custom-note limit is hit, send clean note-less connection requests.
   - Verify `Pending` / `"Invitation sent"` and log to `Networking`.
4. **Jobs Reach Out / Follow-Up Messaging**:
   - Check `/messaging/` and newly accepted connections (`My Network -> Connections -> Recently added`).
   - Send a concise 3–4 line pitch referencing the exact applied job title/URL, relevant project/impact (`20–30%` API speedup, multi-tenant RBAC ERP, OpenAI/Gemini automation), `30 days` notice, and portfolio (`https://gyanport.netlify.app`). Log outreach date & reply status in `Networking`.
5. **LinkedIn Content Publishing (Telegram Approval-Gated)**:
   - Never publish a LinkedIn post without explicit user approval via Telegram (`@gyan_job_agent_bot` via `notification_agent.send_telegram` + `getUpdates`) or chat.
   - Ground every post strictly in verified projects/metrics from `data/candidate_profile.json` across 6 high-ROI categories (1: Architecture & Performance Case Studies, 2: AI & Automation ROI, 3: Build-in-Public Product Showcases, 4: Practical Code & Engineering Tips, 5: 0-to-1 MVP & Freelance Problem-Solution, 6: Engineering Lessons & Availability Signals).
   - Attach a clean `1200×675` visual (via `image-generator` or Playwright HTML-to-PNG fallback staged in `browser_sandbox/uploads/`), verify live post URL on feed, and send confirmation link to Telegram.

### Cutshort (`https://cutshort.io`) — Profile, Notifications, Invites, Apply & Message Reply Flow
1. **Profile (`/profile/candidate-dashboard` & edit signal)**: Maintain `4 years` exp, `5.5 LPA` current, `12 LPA` expected, `30 days` notice, priority cities + Remote, and full skill tags. Note Cloudflare Turnstile may block automated resume PDF upload (`TurnstileError 300030`) — continue with existing resume and alert user if manual upload is needed.
2. **Pending Job Notifications (Bell Icon / Alerts)**: Check Cutshort notifications first for any pending/invited job alerts and apply/fill matching ones immediately.
3. **Messages — Invited by Companies (`/profile/candidate-conversations`)**: Check the **"Invited by companies"** section, review each invitation against Gyan's stack/location/CTC, accept & reply to matching invites with verified defaults, and skip clear mismatches (log status).
4. **Messages — Applied Awaiting Decision (`/profile/candidate-conversations`)**: Go through the **"Applied awaiting decision"** threads below it; answer any unanswered recruiter messages, screening questions, or follow-ups using verified defaults (`Current CTC: 5.5 LPA`, `Expected CTC: 12 LPA`, `Notice Period: 30 days`, `Phone: +91 79850 79740`, `Email: codergyanprakash@gmail.com`, plus tailored role fit from `cover_letters/`).
5. **Job Apply (`/profile/all-jobs` & `/jobs`)**: Apply to strong matches (`Apply to this job`) and verify `View conversation`.
6. **Interview / Callback Escalation**: If a recruiter asks for an interview slot, calendar confirmation, or a call outside verified parameters, notify the user immediately (chat + Telegram alert) and update `Applications` (`Status: Recruiter Replied / Interview`) & `Networking`.

### Wellfound (`https://wellfound.com`) — Startup & Remote Apply Flow
1. **Profile Check (`/profile`)**: Ensure Gyan's role (`Full Stack Engineer`), experience (`3.5+ yrs`), locations (`Bengaluru`, `Delhi NCR`, `Pune`, `Hyderabad`, `Chennai`, `Remote`), salary expectation (`12 LPA` / USD equivalent for remote), `30 days` notice, LinkedIn/GitHub/Portfolio URLs, and tailored PDF resume are up to date.
2. **Search & Apply (`/jobs`)**:
   - Filter by `Software Engineering` / `Full Stack` / `Frontend` / `Backend` / `AI`, `India` + `Remote` (or `Remote Anywhere` open to India), `2–5 years`.
   - Prioritize Angular, Node.js/NestJS, Spring Boot, PostgreSQL/MySQL, React/Next.js, and LLM/RAG startups.
   - Write a crisp 3–4 sentence custom note to the founder/hiring manager tailored from `cover_letters/` (highlighting relevant domain impact + 30-day notice).
   - Verify `"Applied"` state and log to `Applications` (`Portal: Wellfound`) + `data/job_agent.db`.

### Instahyre (`https://www.instahyre.com`) & Indeed (`https://in.indeed.com`)
- **Instahyre**: Filter by `Full Stack` on `/candidate/opportunities/`, click `View job` → `Apply`, verify `Applied jobs` increment or confirmation toast.
- **Indeed**: Keep Minimum Base Pay at `₹12,00,000/yr`, Work Mode `Remote, Hybrid work, In-person`, Relocation anywhere, and updated Skills. Stop immediately if `smartapply.indeed.com` triggers Google reCAPTCHA ("I'm not a robot") and let user submit or collect `Indeed Apply - Ready` + `External Apply - Queued` links.

### Greenhouse / Lever / Ashby & External Company Portals
- **Single-Origin Upload Rule**: Stage the chosen tailored PDF in `<Artifact Directory Path>/browser_sandbox/uploads/<filename>` and stay on one origin per batch because cross-domain redirects wipe `uploads/`.
- **OTP & Bot Checks**: Pause on Greenhouse 8-char email verification OTP (`codergyanprakash@gmail.com`) and Ashby `BOT_CHECK_DETECTED` challenges.

### Google Sheets Sync (`gsheets` CLI) & Telegram Notifications
- Always run bare `gsheets` inside the sandbox (`readonly`, `mutate batch`, `autosize`). If `gsheets` fails with `SEC_E_UNTRUSTED_ROOT` downloading its binary, run `& "<skill>\scripts\gsheets.cmd" --version` once with host network access, then return to bare `gsheets`.
- On any DNS/TLS failure, persist immediately to `Applications_Pending_Sync.csv` and `Skills_and_Learning.csv`.
- **Telegram Alerts**: Use `agents/notification_agent.py` (`notification_agent.send_telegram(...)` or `notification_agent.dispatch_daily_report(db)`) with `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID` configured in `.env`. Send structured summaries covering applied counts by portal/channel, recruiter replies (NVites / Cutshort / LinkedIn / Wellfound), pending CAPTCHA/OTP actions, and Google Sheet sync status.
