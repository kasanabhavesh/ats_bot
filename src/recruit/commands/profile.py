from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from recruit.config import get_settings
from recruit.core.profile.import_resume import import_profile

console = Console()
profile_app = typer.Typer(help="Profile management")


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    app.add_typer(profile_app, name="profile")

    @profile_app.command("import")
    def profile_import(
        from_resume: Path = typer.Option(..., "--from-resume", help="Path to resume.ts"),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Import master profile from portfolio resume.ts."""
        settings = get_settings(data_dir)
        settings.ensure_dirs()
        path = Path(from_resume)
        if not path.exists():
            console.print(f"[red]File not found: {path}[/red]")
            raise typer.Exit(1)
        master = import_profile(path, settings.profile_path)
        console.print(f"[green]Profile saved[/green] to {settings.profile_path}")
        console.print(f"  Name: {master.get('basics', {}).get('name')}")

    @profile_app.command("validate")
    def profile_validate(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Validate master profile JSON."""
        settings = get_settings(data_dir)
        path = settings.profile_path
        if not path.exists():
            console.print("[red]Profile missing. Run recruit profile import[/red]")
            raise typer.Exit(1)
        data = json.loads(path.read_text(encoding="utf-8"))
        required = ["basics", "experience", "skills"]
        missing = [k for k in required if k not in data]
        if missing:
            console.print(f"[red]Missing keys: {missing}[/red]")
            raise typer.Exit(1)
        console.print("[green]Profile valid[/green]")
