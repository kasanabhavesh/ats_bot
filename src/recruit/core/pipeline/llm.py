from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from recruit.config import Settings


def get_client(settings: Settings) -> OpenAI | None:
    if not settings.env.openai_api_key:
        return None
    kwargs: dict[str, Any] = {"api_key": settings.env.openai_api_key}
    if settings.env.openai_base_url:
        kwargs["base_url"] = settings.env.openai_base_url
    return OpenAI(**kwargs)


def chat_json(settings: Settings, system: str, user: str) -> dict[str, Any]:
    client = get_client(settings)
    if not client:
        return _mock_response(user)
    resp = client.chat.completions.create(
        model=settings.env.openai_model,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )
    content = resp.choices[0].message.content or "{}"
    return json.loads(content)


def _mock_response(user: str) -> dict[str, Any]:
    if "score_fit" in user:
        return {
            "score": 78,
            "reasons": ["Strong distributed systems background", "Senior title match"],
            "red_flags": [],
            "must_have_gaps": [],
        }
    if "tailor_documents" in user:
        return {
            "tailored_experience": [],
            "emphasis_skills": ["Kafka", "Kubernetes", "TypeScript"],
            "cover_letter": (
                "Dear Hiring Manager,\n\n"
                "I am excited to apply for this role. With 11 years of experience "
                "building event-driven platforms and cloud-native systems, I believe "
                "I can contribute immediately to your team.\n\n"
                "Best regards,\nBhavesh Kasana"
            ),
        }
    return {"score": 50, "reasons": [], "red_flags": [], "must_have_gaps": []}
