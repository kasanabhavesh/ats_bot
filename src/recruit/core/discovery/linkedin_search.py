from __future__ import annotations

import random
import re
import time
from urllib.parse import quote_plus

from playwright.sync_api import sync_playwright

from recruit.config import Settings
from recruit.core.discovery.base import JobListing


class LinkedInSearchDiscovery:
    def fetch(self, settings: Settings) -> list[JobListing]:
        if not settings.linkedin_state_path.exists():
            return []

        keywords = settings.app.search.keywords[0]
        location = settings.app.search.location
        max_cards = settings.app.linkedin_max_cards_per_run
        search_url = (
            "https://www.linkedin.com/jobs/search/"
            f"?keywords={quote_plus(keywords)}&location={quote_plus(location)}"
        )

        listings: list[JobListing] = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context(storage_state=str(settings.linkedin_state_path))
            page = context.new_page()
            try:
                page.goto(search_url, wait_until="domcontentloaded", timeout=60000)
                time.sleep(random.uniform(1.5, 2.5))
                for _ in range(5):
                    page.mouse.wheel(0, 1200)
                    time.sleep(random.uniform(0.8, 1.5))

                cards = page.locator("div.base-card").all()[:max_cards]
                for card in cards:
                    try:
                        title_el = card.locator("h3.base-search-card__title")
                        company_el = card.locator("h4.base-search-card__subtitle")
                        location_el = card.locator("span.job-search-card__location")
                        link_el = card.locator("a.base-card__full-link")
                        if link_el.count() == 0:
                            continue
                        href = link_el.first.get_attribute("href") or ""
                        job_id_match = re.search(r"(\d{8,})", href)
                        listings.append(
                            JobListing(
                                source="linkedin",
                                external_id=job_id_match.group(1) if job_id_match else None,
                                url=href.split("?")[0],
                                title=title_el.first.inner_text().strip(),
                                company=company_el.first.inner_text().strip(),
                                location=location_el.first.inner_text().strip()
                                if location_el.count()
                                else None,
                                description=None,
                                posted_at=None,
                                easy_apply=True,
                            )
                        )
                    except Exception:
                        continue
            finally:
                context.close()
                browser.close()
        return listings
