from __future__ import annotations

import importlib.util
import shutil
import sys

import typer
from rich.console import Console
from rich.table import Table

from recruit import __version__
from recruit.config import get_settings

console = Console()


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    @app.command("doctor")
    def doctor_cmd(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Verify install: Python, deps, Playwright, config, DB."""
        settings = get_settings(data_dir)
        table = Table(title="recruit doctor")
        table.add_column("Check")
        table.add_column("Status")

        table.add_row("recruit version", __version__)
        table.add_row("Python", sys.version.split()[0])
        table.add_row("recruit on PATH", shutil.which("recruit") or "not found (use venv)")

        for mod in ["typer", "httpx", "openai", "playwright", "jinja2", "yaml"]:
            ok = importlib.util.find_spec(mod) is not None
            table.add_row(f"import {mod}", "ok" if ok else "MISSING")

        try:
            from playwright.sync_api import sync_playwright

            with sync_playwright() as p:
                b = p.chromium.launch(headless=True)
                b.close()
            table.add_row("Playwright Chromium", "ok")
        except Exception as e:
            table.add_row("Playwright Chromium", f"FAIL — run: playwright install chromium ({e})")

        table.add_row("data dir", str(settings.data_dir))
        table.add_row("config.yaml", "ok" if (settings.data_dir / "config.yaml").exists() else "missing — run recruit init")
        table.add_row("profile", "ok" if settings.profile_path.exists() else "missing — run recruit profile import")
        table.add_row(
            "LinkedIn session",
            "ok" if settings.linkedin_state_path.exists() else "missing — run recruit login",
        )

        if settings.db_path.exists():
            from recruit.core.db.repository import Repository

            Repository(settings).init_db()
            counts = Repository(settings).status_counts()
            table.add_row("database", f"ok ({sum(counts.values())} jobs)")
            last = Repository(settings).last_run()
            if last:
                table.add_row("last worker run", last.finished_at or last.started_at)
        else:
            table.add_row("database", "missing — run recruit init")

        console.print(table)
