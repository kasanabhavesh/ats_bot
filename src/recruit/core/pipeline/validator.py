from __future__ import annotations

import re
from typing import Any


def validate_tailored_profile(
    original: dict[str, Any], tailored: dict[str, Any]
) -> tuple[bool, list[str]]:
    errors: list[str] = []
    orig_companies = {
        e.get("company", "").lower()
        for e in original.get("experience", [])
        if e.get("company")
    }
    for exp in tailored.get("experience", []):
        company = (exp.get("company") or "").lower()
        if company and company not in orig_companies:
            errors.append(f"Unknown company introduced: {exp.get('company')}")

    orig_text = json_dump(original)
    tailored_text = json_dump(tailored)
    date_pattern = re.compile(r"\b(19|20)\d{2}\b")
    new_dates = set(date_pattern.findall(tailored_text)) - set(date_pattern.findall(orig_text))
    if len(new_dates) > 2:
        errors.append("Too many new year references in tailored content")

    return len(errors) == 0, errors


def json_dump(data: dict[str, Any]) -> str:
    import json

    return json.dumps(data)
