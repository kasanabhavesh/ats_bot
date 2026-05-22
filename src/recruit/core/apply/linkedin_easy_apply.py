from __future__ import annotations

import json
import random
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

from recruit.config import Settings
from recruit.core.db.models import Job


def prepare_easy_apply(
    settings: Settings,
    job: Job,
    *,
    headless: bool = False,
) -> dict[str, str | None]:
    """Fill Easy Apply form and stop before submit. Returns paths and status."""
    if not settings.linkedin_state_path.exists():
        raise FileNotFoundError(
            "LinkedIn session not found. Run: recruit login"
        )

    art_dir = settings.artifacts_dir / str(job.id)
    resume_pdf = art_dir / "resume_tailored.pdf"
    if not resume_pdf.exists():
        resume_pdf = art_dir / "resume_tailored.html"
    cover_path = art_dir / "cover_letter.txt"
    cover_text = cover_path.read_text(encoding="utf-8") if cover_path.exists() else ""

    profile_path = settings.profile_path
    qa_bank: dict = {}
    if profile_path.exists():
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        qa_bank = data.get("qa_bank", {})

    screenshot_path = art_dir / "easy_apply_screenshot.png"
    notes: list[str] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(storage_state=str(settings.linkedin_state_path))
        page = context.new_page()
        try:
            page.goto(job.url, wait_until="domcontentloaded", timeout=60000)
            time.sleep(random.uniform(1.0, 2.0))

            easy_btn = page.get_by_role("button", name="Easy Apply")
            if easy_btn.count() == 0:
                notes.append("No Easy Apply button — external application")
                return {
                    "screenshot_path": None,
                    "notes": "; ".join(notes),
                    "external": "true",
                }

            easy_btn.first.click()
            time.sleep(1.5)

            if resume_pdf.exists() and resume_pdf.suffix == ".pdf":
                file_input = page.locator('input[type="file"]').first
                if file_input.count():
                    file_input.set_input_files(str(resume_pdf))
                    notes.append("Resume uploaded")

            textarea = page.locator("textarea").first
            if textarea.count() and cover_text:
                textarea.fill(cover_text[:4000])
                notes.append("Cover letter pasted")

            for label, value in qa_bank.items():
                try:
                    field = page.get_by_label(label.replace("_", " ").title())
                    if field.count():
                        field.fill(str(value))
                except Exception:
                    pass

            page.screenshot(path=str(screenshot_path), full_page=True)
            notes.append("Stopped before Submit — review screenshot and submit manually")
        finally:
            context.close()
            browser.close()

    return {
        "screenshot_path": str(screenshot_path) if screenshot_path.exists() else None,
        "notes": "; ".join(notes),
        "external": "false",
    }
