from __future__ import annotations

import typer
from rich.console import Console

from recruit.config import get_settings
from recruit.core.db.repository import Repository
from recruit.core.discovery.base import run_discovery

console = Console()
discover_app = typer.Typer(help="Job discovery")


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    app.add_typer(discover_app, name="discover")

    @discover_app.command("run")
    def discover_run(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Fetch jobs from APIs and LinkedIn (if session exists)."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        repo.init_db()
        listings = run_discovery(settings)
        new_count = 0
        for listing in listings:
            _, created = repo.upsert_listing(listing)
            if created:
                new_count += 1
        console.print(f"Fetched {len(listings)} listings, {new_count} new jobs stored.")
