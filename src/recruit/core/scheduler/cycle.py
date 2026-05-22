from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from recruit.config import Settings
from recruit.core.db.repository import Repository
from recruit.core.discovery.base import run_discovery
from recruit.core.notify.email import send_approval_digest
from recruit.core.pipeline.scorer import save_scoring_artifact, score_job
from recruit.core.pipeline.tailor import save_tailor_artifacts, tailor_for_job
from recruit.core.pipeline.validator import validate_tailored_profile
from recruit.core.render.pdf import render_cover_letter_pdf, render_resume_pdf

logger = logging.getLogger(__name__)


@dataclass
class CycleResult:
    jobs_discovered: int = 0
    jobs_scored: int = 0
    jobs_tailored: int = 0
    errors: list[str] = field(default_factory=list)


def _load_profile(settings: Settings) -> dict | None:
    path = settings.profile_path
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def run_cycle(settings: Settings) -> CycleResult:
    repo = Repository(settings)
    repo.init_db()
    result = CycleResult()
    profile = _load_profile(settings)
    if not profile:
        result.errors.append("Profile missing. Run: recruit profile import --from-resume <path>")
        return result

    listings = run_discovery(settings)
    for listing in listings:
        try:
            _, created = repo.upsert_listing(listing)
            if created:
                result.jobs_discovered += 1
        except Exception as e:
            result.errors.append(f"upsert: {e}")

    for job in repo.jobs_needing_score(limit=settings.app.max_tailor_per_cycle):
        try:
            scoring = score_job(settings, job, profile)
            save_scoring_artifact(settings, job.id, scoring)
            repo.update_job_status(
                job.id,
                "scored",
                fit_score=float(scoring["score"]),
                scoring_json=scoring,
            )
            result.jobs_scored += 1
        except Exception as e:
            result.errors.append(f"score {job.id}: {e}")

    if repo.count_tailored_today() >= settings.app.daily_tailor_cap:
        logger.info("Daily tailor cap reached")
    else:
        remaining = settings.app.daily_tailor_cap - repo.count_tailored_today()
        for job in repo.jobs_needing_tailor(limit=min(settings.app.max_tailor_per_cycle, remaining)):
            try:
                tailor_result = tailor_for_job(settings, job, profile)
                ok, val_errors = validate_tailored_profile(
                    profile, tailor_result.get("tailored_profile", profile)
                )
                if not ok:
                    repo.update_job_status(job.id, "needs_review")
                    result.errors.append(f"validate {job.id}: {val_errors}")
                    continue

                art_dir = save_tailor_artifacts(settings, job.id, tailor_result)
                render_resume_pdf(
                    tailor_result["tailored_profile"],
                    art_dir / "resume_tailored.pdf",
                )
                render_cover_letter_pdf(
                    tailor_result.get("cover_letter", ""),
                    art_dir / "cover_letter.pdf",
                )
                repo.update_job_status(job.id, "pending_approval")
                result.jobs_tailored += 1
            except Exception as e:
                result.errors.append(f"tailor {job.id}: {e}")

    pending = repo.list_jobs(status="pending_approval", limit=20)
    try:
        send_approval_digest(settings, pending)
    except Exception as e:
        result.errors.append(f"email: {e}")

    return result


def record_run(settings: Settings, result: CycleResult, started_at: str, run_id: int) -> None:
    repo = Repository(settings)
    repo.finish_run(
        run_id,
        jobs_discovered=result.jobs_discovered,
        jobs_scored=result.jobs_scored,
        jobs_tailored=result.jobs_tailored,
        errors=result.errors,
        success=len(result.errors) == 0,
        started_at=started_at,
    )


def append_worker_log(settings: Settings, message: str) -> None:
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = settings.logs_dir / "worker.log"
    ts = datetime.now(timezone.utc).isoformat()
    with log_file.open("a", encoding="utf-8") as f:
        f.write(f"[{ts}] {message}\n")
