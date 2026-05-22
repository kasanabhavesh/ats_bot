from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any


def _extract_string(text: str, key: str) -> str | None:
    m = re.search(rf'{key}\s*:\s*"([^"]*)"', text)
    return m.group(1) if m else None


def _resume_data_section(text: str) -> str:
    marker = "export const resumeData"
    idx = text.find(marker)
    if idx == -1:
        return text
    return text[idx:]


def _extract_experience(text: str) -> list[dict[str, Any]]:
    experiences: list[dict[str, Any]] = []
    body = _resume_data_section(text)
    if "experience:" not in body:
        return experiences
    section = body.split("experience:", 1)[1].split("skills:", 1)[0]
    for block in re.finditer(
        r"company\s*:\s*\"([^\"]+)\".*?role\s*:\s*\"([^\"]+)\".*?location\s*:\s*\"([^\"]+)\".*?start\s*:\s*\"([^\"]+)\".*?end\s*:\s*\"([^\"]+)\".*?highlights\s*:\s*\[(.*?)\]",
        section,
        re.DOTALL,
    ):
        highlights_blob = block.group(6)
        highlights = re.findall(r'"([^"]+)"', highlights_blob)
        experiences.append(
            {
                "company": block.group(1),
                "role": block.group(2),
                "location": block.group(3),
                "start": block.group(4),
                "end": block.group(5),
                "highlights": highlights,
            }
        )
    return experiences


def _field(block: str, key: str) -> str | None:
    m = re.search(rf'{key}\s*:\s*"([^"]*)"', block)
    return m.group(1) if m else None


def _extract_skills(text: str) -> list[dict[str, Any]]:
    skills: list[dict[str, Any]] = []
    body = _resume_data_section(text)
    section = body.split("skills:", 1)[-1].split("certifications:", 1)[0]
    categories = re.findall(
        r'category\s*:\s*"([^"]+)"\s*,\s*items\s*:\s*\[([^\]]+)\]',
        section,
        re.DOTALL,
    )
    for cat, items_blob in categories:
        items = re.findall(r'"([^"]+)"', items_blob)
        skills.append({"category": cat, "items": items})
    return skills


def _extract_projects(text: str) -> list[dict[str, Any]]:
    projects: list[dict[str, Any]] = []
    body = _resume_data_section(text)
    section = body.split("projects:", 1)[-1].split("featureFlags:", 1)[0]
    names = re.findall(r'name\s*:\s*"([^"]+)"', section)
    summaries = re.findall(r'summary\s*:\s*"([^"]+)"', section)
    impacts = re.findall(r'impact\s*:\s*"([^"]+)"', section)
    for i, name in enumerate(names):
        projects.append(
            {
                "name": name,
                "summary": summaries[i] if i < len(summaries) else "",
                "impact": impacts[i] if i < len(impacts) else "",
                "tech": [],
            }
        )
    return projects


def parse_resume_ts(path: Path) -> dict[str, Any]:
    text = path.read_text(encoding="utf-8")
    name = _extract_string(text, "name")
    if not name:
        raise ValueError(f"Could not parse resume from {path}")

    master = {
        "basics": {
            "name": name,
            "title": _extract_string(text, "title") or "",
            "summary": (_extract_string(text, "summary") or "").replace("\\n", " "),
            "location": _extract_string(text, "location") or "",
            "email": _extract_string(text, "email") or "",
            "phone": _extract_string(text, "phone") or "",
            "socials": [
                {"label": "GitHub", "href": m}
                for m in re.findall(r'href\s*:\s*"(https://github.com[^"]+)"', text)
            ]
            + [
                {"label": "LinkedIn", "href": m}
                for m in re.findall(r'href\s*:\s*"(https://[^"]*linkedin[^"]+)"', text)
            ],
        },
        "experience": _extract_experience(text),
        "skills": _extract_skills(text),
        "certifications": [],
        "projects": _extract_projects(text),
        "preferences": {
            "roles": [_extract_string(text, "title") or ""],
            "locations": [_extract_string(text, "location") or ""],
            "remote": True,
            "exclude_keywords": [],
        },
        "qa_bank": {
            "work_authorization": "Authorized to work in India",
            "notice_period": "As per company policy",
            "years_experience": "11",
            "willing_to_relocate": "Yes, for the right role",
        },
        "bullet_bank": {},
    }
    return master


def import_profile(from_resume: Path, output: Path) -> dict[str, Any]:
    master = parse_resume_ts(from_resume)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(master, indent=2), encoding="utf-8")
    return master
