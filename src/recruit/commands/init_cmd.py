from __future__ import annotations

import shutil
from pathlib import Path

import typer
from rich.console import Console

from recruit.config import get_settings

console = Console()


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    @app.command("init")
    def init_cmd(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Create ~/.recruit dirs, default config, and SQLite database."""
        settings = get_settings(data_dir)
        settings.ensure_dirs()
        repo_parent = Path(__file__).resolve().parents[3]
        example = repo_parent / "config.yaml.example"
        dest = settings.data_dir / "config.yaml"
        if example.exists() and not dest.exists():
            shutil.copy(example, dest)
            console.print(f"[green]Created[/green] {dest}")
        env_example = repo_parent / ".env.example"
        env_dest = settings.data_dir / ".env"
        if env_example.exists() and not env_dest.exists():
            shutil.copy(env_example, env_dest)
            console.print(f"[green]Created[/green] {env_dest}")

        from recruit.core.db.repository import Repository

        Repository(settings).init_db()
        console.print(f"[green]Initialized[/green] database at {settings.db_path}")
        console.print("Next: recruit profile import --from-resume <path>")
