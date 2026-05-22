from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from recruit.config import Settings
from recruit.core.db.models import Job
from recruit.core.pipeline.llm import chat_json


SCORE_SYSTEM = """You are a job fit scorer. Return JSON only with keys:
score (0-100), reasons (array of strings), red_flags (array), must_have_gaps (array).
Never invent candidate experience. Base score only on provided profile and job description."""


def score_job(settings: Settings, job: Job, profile: dict[str, Any]) -> dict[str, Any]:
    user = json.dumps(
        {
            "task": "score_fit",
            "profile": {
                "title": profile.get("basics", {}).get("title"),
                "summary": profile.get("basics", {}).get("summary"),
                "experience": profile.get("experience", [])[:3],
                "skills": profile.get("skills", []),
                "preferences": profile.get("preferences", {}),
            },
            "job": {
                "title": job.title,
                "company": job.company,
                "location": job.location,
                "description": (job.description or "")[:8000],
            },
            "exclude_keywords": settings.app.preferences.exclude_keywords,
        },
        indent=2,
    )
    result = chat_json(settings, SCORE_SYSTEM, user)
    result["score"] = max(0, min(100, int(result.get("score", 0))))
    return result


def save_scoring_artifact(settings: Settings, job_id: int, scoring: dict[str, Any]) -> Path:
    art_dir = settings.artifacts_dir / str(job_id)
    art_dir.mkdir(parents=True, exist_ok=True)
    path = art_dir / "scoring.json"
    path.write_text(json.dumps(scoring, indent=2), encoding="utf-8")
    return path
