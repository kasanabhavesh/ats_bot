from pathlib import Path

import json

from recruit.config import Settings
from recruit.core.db.models import Job
from recruit.core.pipeline.scorer import score_job
from recruit.core.pipeline.tailor import tailor_for_job


def test_score_job_mock(tmp_path):
    settings = Settings(tmp_path)
    settings.ensure_dirs()
    profile = {
        "basics": {"title": "Engineer", "summary": "11 years backend"},
        "experience": [{"company": "Acme", "role": "Engineer", "highlights": ["Built APIs"]}],
        "skills": [],
        "preferences": {},
    }
    job = Job(
        id=1,
        dedupe_hash="x",
        source="test",
        external_id=None,
        url="https://example.com/job",
        title="Principal Engineer",
        company="Acme",
        location="Remote",
        description="Kafka, Kubernetes, distributed systems",
        posted_at=None,
        easy_apply=False,
        status="discovered",
        fit_score=None,
        scoring_json=None,
    )
    result = score_job(settings, job, profile)
    assert 0 <= result["score"] <= 100
    assert "reasons" in result


def test_tailor_job_mock(tmp_path):
    settings = Settings(tmp_path)
    profile_path = settings.profile_path
    profile_path.parent.mkdir(parents=True, exist_ok=True)
    profile = {
        "basics": {"name": "Test", "summary": "Engineer"},
        "experience": [],
        "skills": [],
    }
    profile_path.write_text(json.dumps(profile))
    job = Job(
        id=1,
        dedupe_hash="x",
        source="test",
        external_id=None,
        url="https://example.com",
        title="Engineer",
        company="Co",
        location=None,
        description="Python role",
        posted_at=None,
        easy_apply=False,
        status="scored",
        fit_score=80.0,
        scoring_json=None,
    )
    result = tailor_for_job(settings, job, profile)
    assert "cover_letter" in result
    assert "tailored_profile" in result
