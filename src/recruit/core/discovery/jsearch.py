from __future__ import annotations

import httpx

from recruit.config import Settings
from recruit.core.discovery.base import JobListing


class JSearchDiscovery:
    def fetch(self, settings: Settings) -> list[JobListing]:
        api_key = settings.env.rapidapi_key
        if not api_key:
            return []

        query = " ".join(settings.app.search.keywords[:2])
        location = settings.app.search.location
        url = "https://jsearch.p.rapidapi.com/search"
        headers = {
            "X-RapidAPI-Key": api_key,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        params = {
            "query": f"{query} in {location}",
            "page": "1",
            "num_pages": "1",
            "date_posted": "week",
        }
        listings: list[JobListing] = []
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url, headers=headers, params=params)
            resp.raise_for_status()
            data = resp.json()
        for item in data.get("data", []):
            listings.append(
                JobListing(
                    source="jsearch",
                    external_id=item.get("job_id"),
                    url=item.get("job_apply_link") or item.get("job_google_link", ""),
                    title=item.get("job_title", "Unknown"),
                    company=item.get("employer_name", "Unknown"),
                    location=item.get("job_city") or item.get("job_country"),
                    description=item.get("job_description"),
                    posted_at=item.get("job_posted_at_datetime_utc"),
                    easy_apply="linkedin" in (item.get("job_apply_link") or "").lower(),
                )
            )
        return listings
