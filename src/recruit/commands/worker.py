from __future__ import annotations

import typer
from rich.console import Console
from rich.table import Table

from recruit.config import get_settings
from recruit.core.db.repository import Repository
from recruit.core.scheduler.cycle import run_cycle
from recruit.core.scheduler.worker import WorkerController

console = Console()
worker_app = typer.Typer(help="Foreground worker (Ctrl+C to stop)")


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    app.add_typer(worker_app, name="worker")

    @worker_app.command("start")
    def worker_start(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Run continuous discovery/score/tailor loop in this Terminal."""
        settings = get_settings(data_dir)
        WorkerController(settings).run_foreground()

    @worker_app.command("status")
    def worker_status(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Show last worker run from database (not process liveness)."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        last = repo.last_run()
        table = Table(title="Worker status")
        table.add_column("Field")
        table.add_column("Value")
        if not last:
            table.add_row("last run", "none — run recruit worker start or recruit run-once")
        else:
            table.add_row("started", last.started_at)
            table.add_row("finished", last.finished_at or "in progress?")
            table.add_row("duration (s)", str(last.duration_seconds or ""))
            table.add_row("discovered", str(last.jobs_discovered))
            table.add_row("scored", str(last.jobs_scored))
            table.add_row("tailored", str(last.jobs_tailored))
            table.add_row("success", "yes" if last.success else "no")
            if last.errors:
                table.add_row("errors", last.errors[:500])
        console.print(table)

    @app.command("run-once")
    def run_once_cmd(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Single discovery + score + tailor cycle."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        repo.init_db()
        from datetime import datetime, timezone

        from recruit.core.scheduler.cycle import record_run

        started = datetime.now(timezone.utc).isoformat()
        run_id = repo.start_run()
        result = run_cycle(settings)
        record_run(settings, result, started, run_id)
        console.print(
            f"Done: +{result.jobs_discovered} discovered, "
            f"{result.jobs_scored} scored, {result.jobs_tailored} tailored"
        )
        if result.errors:
            for err in result.errors:
                console.print(f"[yellow]{err}[/yellow]")
