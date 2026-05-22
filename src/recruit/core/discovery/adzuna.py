from __future__ import annotations

import httpx

from recruit.config import Settings
from recruit.core.discovery.base import JobListing


class AdzunaDiscovery:
    def fetch(self, settings: Settings) -> list[JobListing]:
        app_id = settings.env.adzuna_app_id
        app_key = settings.env.adzuna_app_key
        if not app_id or not app_key:
            return []

        country = settings.env.adzuna_country
        keywords = " ".join(settings.app.search.keywords[:2])
        location = settings.app.search.location
        url = f"https://api.adzuna.com/v1/api/jobs/{country}/search/1"
        params = {
            "app_id": app_id,
            "app_key": app_key,
            "results_per_page": 25,
            "what": keywords,
            "where": location,
        }
        listings: list[JobListing] = []
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()
        for item in data.get("results", []):
            listings.append(
                JobListing(
                    source="adzuna",
                    external_id=str(item.get("id", "")),
                    url=item.get("redirect_url") or item.get("url", ""),
                    title=item.get("title", "Unknown"),
                    company=item.get("company", {}).get("display_name", "Unknown"),
                    location=item.get("location", {}).get("display_name"),
                    description=item.get("description"),
                    posted_at=item.get("created"),
                    easy_apply=False,
                )
            )
        return listings
