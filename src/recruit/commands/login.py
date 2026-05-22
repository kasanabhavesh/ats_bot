from __future__ import annotations

import time

import typer
from rich.console import Console
from playwright.sync_api import sync_playwright

from recruit.config import get_settings

console = Console()


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    @app.command("login")
    def login_cmd(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Open LinkedIn in a headed browser; log in manually, then press Enter."""
        settings = get_settings(data_dir)
        settings.ensure_dirs()
        state_path = settings.linkedin_state_path
        console.print("Opening LinkedIn — log in manually in the browser window.")
        console.print("When done, return here and press Enter to save the session.")

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=False)
            context = browser.new_context()
            page = context.new_page()
            page.goto("https://www.linkedin.com/login", wait_until="domcontentloaded")
            input("Press Enter after you have logged in...")
            time.sleep(1)
            context.storage_state(path=str(state_path))
            context.close()
            browser.close()

        console.print(f"[green]Session saved[/green] to {state_path}")
