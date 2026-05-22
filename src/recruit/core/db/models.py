from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class Job:
    id: int | None
    dedupe_hash: str
    source: str
    external_id: str | None
    url: str
    title: str
    company: str
    location: str | None
    description: str | None
    posted_at: str | None
    easy_apply: bool
    status: str
    fit_score: float | None
    scoring_json: str | None
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row: Any) -> Job:
        return cls(
            id=row["id"],
            dedupe_hash=row["dedupe_hash"],
            source=row["source"],
            external_id=row["external_id"],
            url=row["url"],
            title=row["title"],
            company=row["company"],
            location=row["location"],
            description=row["description"],
            posted_at=row["posted_at"],
            easy_apply=bool(row["easy_apply"]),
            status=row["status"],
            fit_score=row["fit_score"],
            scoring_json=row["scoring_json"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )


@dataclass
class RunRecord:
    id: int | None
    started_at: str
    finished_at: str | None
    duration_seconds: float | None
    jobs_discovered: int
    jobs_scored: int
    jobs_tailored: int
    errors: str | None
    success: bool
