from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from recruit.config import Settings
from recruit.core.db.models import Job
from recruit.core.pipeline.llm import chat_json


TAILOR_SYSTEM = """You tailor resume content for a specific job. Return JSON with:
tailored_experience (array of {company, role, highlights} - reorder/emphasize bullets only, never add fake employers),
emphasis_skills (array of strings),
cover_letter (250-350 words, professional).
Use ONLY facts from the provided profile."""


def tailor_for_job(
    settings: Settings, job: Job, profile: dict[str, Any]
) -> dict[str, Any]:
    user = json.dumps(
        {
            "task": "tailor_documents",
            "profile": profile,
            "job": {
                "title": job.title,
                "company": job.company,
                "description": (job.description or "")[:8000],
            },
        },
        indent=2,
    )
    result = chat_json(settings, TAILOR_SYSTEM, user)
    tailored_profile = deepcopy(profile)
    if result.get("tailored_experience"):
        tailored_profile["experience"] = result["tailored_experience"]
    if result.get("emphasis_skills"):
        tailored_profile["emphasis_skills"] = result["emphasis_skills"]
    result["tailored_profile"] = tailored_profile
    result.setdefault(
        "cover_letter",
        f"Dear Hiring Team at {job.company},\n\nI am writing to express interest in the {job.title} role.\n\n"
        f"{profile.get('basics', {}).get('summary', '')}\n\nBest regards,\n"
        f"{profile.get('basics', {}).get('name', '')}",
    )
    return result


def save_tailor_artifacts(
    settings: Settings, job_id: int, tailor_result: dict[str, Any]
) -> Path:
    art_dir = settings.artifacts_dir / str(job_id)
    art_dir.mkdir(parents=True, exist_ok=True)
    (art_dir / "resume.json").write_text(
        json.dumps(tailor_result.get("tailored_profile", {}), indent=2),
        encoding="utf-8",
    )
    (art_dir / "cover_letter.txt").write_text(
        tailor_result.get("cover_letter", ""),
        encoding="utf-8",
    )
    return art_dir
