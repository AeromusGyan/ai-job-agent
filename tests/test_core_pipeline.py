import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from agents.matching_agent import matching_agent
from agents.resume_agent import resume_agent
from agents.sheets_agent import make_dedupe_key
from agents.verification_agent import verification_agent
from app.main import app
from core.database import Base, get_db


def test_candidate_profile_and_resume_pdf():
    profile = resume_agent.load_profile()
    assert profile["full_name"] == "Gyan Prakash"
    assert profile["compensation_and_availability"]["expected_ctc_lpa"] == 12.0
    skills = resume_agent.get_all_skills(profile)
    assert "Spring Boot" in skills
    assert "Node.js" in skills

    pdf_info = resume_agent.parse_resume_pdf(str(Path(__file__).resolve().parent.parent / "Gyan_Prakash_Resume_v5.pdf"))
    assert pdf_info["char_count"] > 500


def test_matching_agent_weighted_scoring():
    strong_job = {
        "title": "Full Stack Software Engineer (Angular + Node.js + Spring Boot)",
        "company": "TestSaaS",
        "location": "Bengaluru, India",
        "work_mode": "Hybrid",
        "experience_required": "3-5 years",
        "salary_range": "14 LPA",
        "primary_stack": "Angular, TypeScript, Node.js, Spring Boot, MySQL, AWS",
        "description": "Build scalable REST APIs, microservices, and Angular frontend with MySQL and AWS.",
    }
    res = matching_agent._score_heuristic(strong_job, resume_agent.load_profile())
    assert res["match_score"] >= 80.0
    assert res["match_label"] in ("Strong Match", "Excellent Match")
    assert "angular" in res["matched_skills"]
    assert "spring boot" in res["matched_skills"]


def test_verification_and_dedupe():
    k1 = make_dedupe_key("https://boards.greenhouse.io/bloomreach/jobs/8088545/")
    k2 = make_dedupe_key("https://boards.greenhouse.io/bloomreach/jobs/8088545")
    assert k1 == k2

    blk = verification_agent.detect_bot_or_auth_block("https://example.com", "Please complete Cloudflare Turnstile")
    assert blk is not None

    ver = verification_agent.verify_submission("https://job-boards.greenhouse.io/x/confirmation", "Thank you for applying!")
    assert ver["verified"] is True


def test_fastapi_endpoints():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    client = TestClient(app)

    assert client.get("/api/health").status_code == 200
    assert client.get("/api/metrics").status_code == 200
    assert client.get("/api/jobs").status_code == 200
    assert client.get("/api/profile").json()["full_name"] == "Gyan Prakash"
    assert client.get("/api/reports/daily").status_code == 200
    app.dependency_overrides.clear()
