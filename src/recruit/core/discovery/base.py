from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from recruit.config import Settings


@dataclass
class JobListing:
    source: str
    external_id: str | None
    url: str
    title: str
    company: str
    location: str | None
    description: str | None
    posted_at: str | None
    easy_apply: bool = False


class DiscoveryProvider(Protocol):
    def fetch(self, settings: Settings) -> list[JobListing]: ...


def run_discovery(settings: Settings) -> list[JobListing]:
    from recruit.core.discovery.adzuna import AdzunaDiscovery
    from recruit.core.discovery.jsearch import JSearchDiscovery
    from recruit.core.discovery.linkedin_search import LinkedInSearchDiscovery

    listings: list[JobListing] = []
    providers: list[DiscoveryProvider] = [
        AdzunaDiscovery(),
        JSearchDiscovery(),
    ]
    if settings.app.linkedin_search_enabled and settings.linkedin_state_path.exists():
        providers.append(LinkedInSearchDiscovery())

    max_jobs = settings.app.max_jobs_per_discovery_run
    for provider in providers:
        try:
            batch = provider.fetch(settings)
            listings.extend(batch)
            if len(listings) >= max_jobs:
                break
        except Exception:
            continue
    return listings[:max_jobs]
