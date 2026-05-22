from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Iterator

from recruit.config import Settings
from recruit.core.db.models import Job, RunRecord
from recruit.core.db.schema import SCHEMA_SQL
from recruit.core.discovery.base import JobListing


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.lower().strip())


def make_dedupe_hash(company: str, title: str, location: str | None) -> str:
    parts = [normalize_text(company), normalize_text(title), normalize_text(location or "")]
    return "|".join(parts)


class Repository:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.db_path = settings.db_path

    def init_db(self) -> None:
        self.settings.ensure_dirs()
        with self._connect() as conn:
            conn.executescript(SCHEMA_SQL)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def upsert_listing(self, listing: JobListing) -> tuple[Job | None, bool]:
        dedupe = make_dedupe_hash(listing.company, listing.title, listing.location)
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            existing = conn.execute(
                "SELECT id FROM jobs WHERE dedupe_hash = ?", (dedupe,)
            ).fetchone()
            if existing:
                return None, False
            cur = conn.execute(
                """
                INSERT INTO jobs (
                    dedupe_hash, source, external_id, url, title, company,
                    location, description, posted_at, easy_apply, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'discovered', ?, ?)
                """,
                (
                    dedupe,
                    listing.source,
                    listing.external_id,
                    listing.url,
                    listing.title,
                    listing.company,
                    listing.location,
                    listing.description,
                    listing.posted_at,
                    1 if listing.easy_apply else 0,
                    now,
                    now,
                ),
            )
            job_id = cur.lastrowid
        job = self.get_job(int(job_id))
        return job, True

    def get_job(self, job_id: int) -> Job | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return Job.from_row(row) if row else None

    def get_job_by_url(self, url: str) -> Job | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE url = ?", (url,)).fetchone()
        return Job.from_row(row) if row else None

    def list_jobs(self, status: str | None = None, limit: int = 100) -> list[Job]:
        with self._connect() as conn:
            if status:
                rows = conn.execute(
                    "SELECT * FROM jobs WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,)
                ).fetchall()
        return [Job.from_row(r) for r in rows]

    def status_counts(self) -> dict[str, int]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT status, COUNT(*) as c FROM jobs GROUP BY status"
            ).fetchall()
        return {r["status"]: r["c"] for r in rows}

    def update_job_status(
        self,
        job_id: int,
        status: str,
        *,
        fit_score: float | None = None,
        scoring_json: dict | None = None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        scoring_str = json.dumps(scoring_json) if scoring_json else None
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE jobs SET status = ?, fit_score = COALESCE(?, fit_score),
                scoring_json = COALESCE(?, scoring_json), updated_at = ?
                WHERE id = ?
                """,
                (status, fit_score, scoring_str, now, job_id),
            )

    def jobs_needing_score(self, limit: int = 20) -> list[Job]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM jobs WHERE status = 'discovered' ORDER BY created_at ASC LIMIT ?",
                (limit,),
            ).fetchall()
        return [Job.from_row(r) for r in rows]

    def jobs_needing_tailor(self, limit: int = 20) -> list[Job]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM jobs WHERE status = 'scored'
                AND fit_score >= ?
                ORDER BY fit_score DESC LIMIT ?
                """,
                (self.settings.app.score_threshold, limit),
            ).fetchall()
        return [Job.from_row(r) for r in rows]

    def count_tailored_today(self) -> int:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) as c FROM jobs
                WHERE status IN ('tailored', 'pending_approval', 'approved', 'applying', 'applied')
                AND date(updated_at) = date('now')
                """
            ).fetchone()
        return int(row["c"]) if row else 0

    def start_run(self) -> int:
        started = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO runs (started_at, success) VALUES (?, 1)", (started,)
            )
            return int(cur.lastrowid)

    def finish_run(
        self,
        run_id: int,
        *,
        jobs_discovered: int,
        jobs_scored: int,
        jobs_tailored: int,
        errors: list[str],
        success: bool,
        started_at: str,
    ) -> None:
        finished = datetime.now(timezone.utc)
        started = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
        duration = (finished - started).total_seconds()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE runs SET finished_at = ?, duration_seconds = ?,
                jobs_discovered = ?, jobs_scored = ?, jobs_tailored = ?,
                errors = ?, success = ?
                WHERE id = ?
                """,
                (
                    finished.isoformat(),
                    duration,
                    jobs_discovered,
                    jobs_scored,
                    jobs_tailored,
                    "\n".join(errors) if errors else None,
                    1 if success else 0,
                    run_id,
                ),
            )

    def last_run(self) -> RunRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM runs ORDER BY id DESC LIMIT 1"
            ).fetchone()
        if not row:
            return None
        return RunRecord(
            id=row["id"],
            started_at=row["started_at"],
            finished_at=row["finished_at"],
            duration_seconds=row["duration_seconds"],
            jobs_discovered=row["jobs_discovered"],
            jobs_scored=row["jobs_scored"],
            jobs_tailored=row["jobs_tailored"],
            errors=row["errors"],
            success=bool(row["success"]),
        )

    def record_application(
        self,
        job_id: int,
        *,
        screenshot_path: str | None,
        notes: str | None,
        error: str | None,
    ) -> None:
        now = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO applications (job_id, submitted_at, notes, screenshot_path, error)
                VALUES (?, ?, ?, ?, ?)
                """,
                (job_id, now, notes, screenshot_path, error),
            )
