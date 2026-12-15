import json
import re
from typing import Any
from agents.resume_agent import resume_agent
from config.settings import settings
from core.llm_client import llm_client
from core.logger import setup_logger

logger = setup_logger("matching_agent")

# Canonical skill keywords for deterministic extraction & matching
KNOWN_TECH_KEYWORDS = [
    "java", "spring boot", "spring", "angular", "typescript", "javascript",
    "node.js", "nodejs", "nestjs", "express", "react", "next.js", "nextjs",
    "mysql", "postgresql", "postgres", "mongodb", "redis", "kafka", "rabbitmq",
    "docker", "kubernetes", "aws", "gcp", "azure", "nginx", "ci/cd", "jenkins",
    "rest", "rest api", "graphql", "websockets", "microservices", "prisma",
    "flutter", "dart", "ionic", "tailwind", "html", "css", "sql", "firebase",
    "openai", "gemini", "llm", "rag", "ai", "agentic", "python", "fastapi",
    "git", "jira", "razorpay", "stripe", "rbac", "oauth2", "jwt",
]


def classify_score(score: float) -> tuple[str, str]:
    if score >= 90:
        return "Excellent Match", "Auto-Apply / Priority Apply"
    if score >= 80:
        return "Strong Match", "Recommended to Apply"
    if score >= 70:
        return "Good Match", "Shortlist / Apply with Review"
    if score >= 60:
        return "Moderate Match", "Review Manually"
    return "Not Recommended", "Skip"


class JobMatchingAgent:
    """Agent 3: Evaluates job descriptions against candidate profile using weighted scoring."""

    WEIGHTS = {
        "technical_skills": 0.30,
        "relevant_experience": 0.20,
        "job_responsibilities": 0.20,
        "designation_match": 0.10,
        "location_work_mode": 0.10,
        "salary_suitability": 0.10,
    }

    def score_job(self, job_data: dict[str, Any], profile: dict[str, Any] | None = None) -> dict[str, Any]:
        profile = profile or resume_agent.load_profile()

        # Try LLM-assisted evaluation first if configured
        if llm_client.is_configured() and settings.LLM_PROVIDER != "heuristic":
            llm_result = self._score_with_llm(job_data, profile)
            if llm_result is not None:
                return llm_result

        return self._score_heuristic(job_data, profile)

    def _score_with_llm(self, job_data: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any] | None:
        system_prompt = (
            "You are an expert technical recruiter and job matching engine. "
            "Evaluate the job strictly against the candidate's verified profile. "
            "Do NOT fabricate skills or experience. Return valid JSON only."
        )
        candidate_summary = {
            "experience_years": profile.get("experience", {}),
            "current_designation": profile.get("current_designation"),
            "skills": profile.get("skills", {}),
            "compensation": profile.get("compensation_and_availability", {}),
            "preferences": profile.get("search_preferences", {}),
        }
        prompt = f"""
Score this job from 0 to 100 using these exact weights:
- technical_skills (30%)
- relevant_experience (20%)
- job_responsibilities (20%)
- designation_match (10%)
- location_work_mode (10%)
- salary_suitability (10%)

Candidate Profile:
{json.dumps(candidate_summary, ensure_ascii=False)}

Job Details:
{json.dumps({k: v for k, v in job_data.items() if k != 'description'}, ensure_ascii=False)}
Description:
{(job_data.get('description') or '')[:3500]}

Return JSON with keys:
{{
  "breakdown": {{
    "technical_skills": <0-100>,
    "relevant_experience": <0-100>,
    "job_responsibilities": <0-100>,
    "designation_match": <0-100>,
    "location_work_mode": <0-100>,
    "salary_suitability": <0-100>
  }},
  "required_skills": [<strings>],
  "matched_skills": [<strings>],
  "missing_skills": [<strings>],
  "reasoning": "<short 1-2 sentence explanation>"
}}
"""
        res = llm_client.generate_json(prompt, system_prompt=system_prompt)
        if not res or "breakdown" not in res:
            return None

        bd = res["breakdown"]
        total = sum(float(bd.get(k, 0)) * w for k, w in self.WEIGHTS.items())
        total = round(max(0.0, min(100.0, total)), 1)
        label, rec = classify_score(total)
        return {
            "match_score": total,
            "match_label": label,
            "recommendation": rec,
            "score_breakdown": bd,
            "required_skills": res.get("required_skills", []),
            "matched_skills": res.get("matched_skills", []),
            "missing_skills": res.get("missing_skills", []),
            "reasoning": res.get("reasoning", ""),
        }

    def _score_heuristic(self, job_data: dict[str, Any], profile: dict[str, Any]) -> dict[str, Any]:
        candidate_skills_raw = resume_agent.get_all_skills(profile)
        candidate_skills_text = " ".join(candidate_skills_raw).lower()

        job_text = " ".join([
            str(job_data.get("title", "")),
            str(job_data.get("primary_stack", "")),
            str(job_data.get("description", "")),
        ]).lower()

        required_skills: list[str] = []
        matched_skills: list[str] = []
        missing_skills: list[str] = []

        for kw in KNOWN_TECH_KEYWORDS:
            pattern = r"(?<![a-z0-9])" + re.escape(kw) + r"(?![a-z0-9])"
            if re.search(pattern, job_text):
                required_skills.append(kw)
                norm_kw = kw.replace("nodejs", "node.js").replace("nextjs", "next.js").replace("postgres", "postgresql")
                if norm_kw in candidate_skills_text or kw in candidate_skills_text:
                    matched_skills.append(kw)
                else:
                    missing_skills.append(kw)

        # 1. Technical skills (30%)
        if required_skills:
            skills_score = min(100.0, (len(matched_skills) / max(1, len(required_skills))) * 100.0 + 15.0)
        else:
            skills_score = 65.0

        # 2. Relevant experience (20%)
        exp_req = str(job_data.get("experience_required", "")).lower()
        cand_exp = float(profile.get("experience", {}).get("industry_years", 3.75))
        exp_score = _score_experience(exp_req, cand_exp)

        # 3. Job responsibilities (20%)
        resp_keywords = ["api", "backend", "frontend", "full stack", "fullstack", "scalable", "database", "cloud", "ui", "microservices"]
        resp_hits = sum(1 for k in resp_keywords if k in job_text)
        resp_score = min(100.0, 45.0 + resp_hits * 10.0)

        # 4. Designation match (10%)
        title_low = str(job_data.get("title", "")).lower()
        target_roles = [r.lower() for r in profile.get("search_preferences", {}).get("target_roles", [])]
        desig_score = 50.0
        for role in target_roles:
            if role in title_low or any(tok in title_low for tok in ["full stack", "fullstack", "software engineer", "software developer", "angular", "node", "java", "spring", "backend"]):
                desig_score = 92.0
                break
        if any(bad in title_low for bad in ["staff", "principal", "director", "vp ", "intern", "freshers"]):
            desig_score = 35.0

        # 5. Location & work mode (10%)
        loc_text = f"{job_data.get('location', '')} {job_data.get('work_mode', '')}".lower()
        pref_locs = [l.lower() for l in profile.get("search_preferences", {}).get("preferred_locations", [])]
        loc_score = 55.0
        if "remote" in loc_text or any(l in loc_text for l in pref_locs):
            loc_score = 95.0
        elif "india" in loc_text:
            loc_score = 80.0

        # 6. Salary & career suitability (10%)
        sal_text = str(job_data.get("salary_range", "")).lower()
        sal_score = 75.0
        if "not disclosed" in sal_text or not sal_text:
            sal_score = 75.0
        elif any(x in sal_text for x in ["12", "14", "15", "16", "18", "20", "24", "competitive"]):
            sal_score = 95.0

        breakdown = {
            "technical_skills": round(skills_score, 1),
            "relevant_experience": round(exp_score, 1),
            "job_responsibilities": round(resp_score, 1),
            "designation_match": round(desig_score, 1),
            "location_work_mode": round(loc_score, 1),
            "salary_suitability": round(sal_score, 1),
        }
        total = round(sum(breakdown[k] * w for k, w in self.WEIGHTS.items()), 1)
        label, rec = classify_score(total)
        return {
            "match_score": total,
            "match_label": label,
            "recommendation": rec,
            "score_breakdown": breakdown,
            "required_skills": required_skills,
            "matched_skills": matched_skills,
            "missing_skills": missing_skills,
            "reasoning": f"Matched {len(matched_skills)}/{len(required_skills)} detected skills; title='{job_data.get('title')}', loc='{job_data.get('location')}'.",
        }


def _score_experience(exp_req: str, cand_exp: float) -> float:
    nums = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", exp_req)]
    if not nums:
        return 80.0
    min_req = nums[0]
    if min_req <= cand_exp + 0.5:
        return 95.0
    if min_req <= cand_exp + 1.5:
        return 75.0
    if min_req <= cand_exp + 3.0:
        return 50.0
    return 25.0


matching_agent = JobMatchingAgent()
