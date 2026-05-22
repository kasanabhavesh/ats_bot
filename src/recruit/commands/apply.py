from __future__ import annotations

import typer
from rich.console import Console

from recruit.config import get_settings
from recruit.core.apply.linkedin_easy_apply import prepare_easy_apply
from recruit.core.db.repository import Repository

console = Console()


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    @app.command("apply")
    def apply_cmd(
        job_id: int = typer.Argument(...),
        headed: bool = typer.Option(True, help="Show browser while filling form"),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Prepare LinkedIn Easy Apply (stops before Submit)."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        job = repo.get_job(job_id)
        if not job:
            console.print(f"[red]Job {job_id} not found[/red]")
            raise typer.Exit(1)
        if job.status not in ("approved", "pending_approval", "applying"):
            console.print(f"[yellow]Job status is {job.status}[/yellow]")

        repo.update_job_status(job_id, "applying")
        try:
            result = prepare_easy_apply(
                settings, job, headless=not headed
            )
            if result.get("external") == "true":
                repo.update_job_status(job_id, "needs_manual")
                art = settings.artifacts_dir / str(job_id)
                console.print(f"External application. Artifacts at: {art}")
            else:
                repo.update_job_status(job_id, "pending_final_confirm")
                console.print(result.get("notes", ""))
                if result.get("screenshot_path"):
                    console.print(f"Screenshot: {result['screenshot_path']}")
                console.print("Review the form and click Submit manually in the browser.")
            repo.record_application(
                job_id,
                screenshot_path=result.get("screenshot_path"),
                notes=result.get("notes"),
                error=None,
            )
        except Exception as e:
            repo.update_job_status(job_id, "failed")
            repo.record_application(job_id, screenshot_path=None, notes=None, error=str(e))
            console.print(f"[red]Apply failed:[/red] {e}")
            raise typer.Exit(1) from e
