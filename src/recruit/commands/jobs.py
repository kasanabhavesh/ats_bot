from __future__ import annotations

import json

import typer
from rich.console import Console
from rich.table import Table

from recruit.config import get_settings
from recruit.core.db.repository import Repository
from recruit.core.discovery.base import JobListing
from recruit.core.pipeline.scorer import save_scoring_artifact, score_job
from recruit.core.pipeline.tailor import save_tailor_artifacts, tailor_for_job
from recruit.core.pipeline.validator import validate_tailored_profile
from recruit.core.render.pdf import render_cover_letter_pdf, render_resume_pdf
console = Console()
jobs_app = typer.Typer(help="Job management")


def register(app: typer.Typer, data_dir_opt: typer.Option) -> None:
    app.add_typer(jobs_app, name="jobs")

    @app.command("status")
    def status_cmd(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Job counts by status."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        counts = repo.status_counts()
        table = Table(title="Job status")
        table.add_column("Status")
        table.add_column("Count")
        for status, count in sorted(counts.items()):
            table.add_row(status, str(count))
        if not counts:
            table.add_row("(empty)", "0")
        console.print(table)

    @jobs_app.command("list")
    def jobs_list(
        status: str | None = typer.Option(None, help="Filter by status"),
        limit: int = typer.Option(20, help="Max rows"),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """List jobs."""
        settings = get_settings(data_dir)
        jobs = Repository(settings).list_jobs(status=status, limit=limit)
        table = Table(title=f"Jobs{f' ({status})' if status else ''}")
        table.add_column("ID")
        table.add_column("Score")
        table.add_column("Title")
        table.add_column("Company")
        table.add_column("Status")
        for j in jobs:
            table.add_row(
                str(j.id),
                str(j.fit_score or ""),
                j.title[:40],
                j.company[:30],
                j.status,
            )
        console.print(table)

    @jobs_app.command("show")
    def jobs_show(
        job_id: int = typer.Argument(..., help="Job ID"),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Show job details."""
        settings = get_settings(data_dir)
        job = Repository(settings).get_job(job_id)
        if not job:
            console.print(f"[red]Job {job_id} not found[/red]")
            raise typer.Exit(1)
        console.print(f"[bold]{job.title}[/bold] @ {job.company}")
        console.print(f"URL: {job.url}")
        console.print(f"Status: {job.status}  Score: {job.fit_score}")
        console.print(f"Location: {job.location}")
        art = settings.artifacts_dir / str(job_id)
        if art.exists():
            console.print(f"Artifacts: {art}")
        if job.description:
            console.print(job.description[:1500])

    @app.command("review")
    def review_cmd(
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """List jobs pending approval."""
        settings = get_settings(data_dir)
        jobs = Repository(settings).list_jobs(status="pending_approval", limit=50)
        if not jobs:
            console.print("No jobs pending approval.")
            return
        table = Table(title="Pending approval")
        table.add_column("ID")
        table.add_column("Score")
        table.add_column("Title")
        table.add_column("Company")
        for j in jobs:
            table.add_row(str(j.id), str(j.fit_score or ""), j.title, j.company)
        console.print(table)
        console.print("Approve: recruit approve <id>")

    @app.command("approve")
    def approve_cmd(
        job_id: int = typer.Argument(...),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Approve a job for application."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        job = repo.get_job(job_id)
        if not job:
            console.print(f"[red]Job {job_id} not found[/red]")
            raise typer.Exit(1)
        repo.update_job_status(job_id, "approved")
        console.print(f"Approved job {job_id}. Run: recruit apply {job_id}")

    @app.command("reject")
    def reject_cmd(
        job_id: int = typer.Argument(...),
        reason: str = typer.Option("", help="Rejection reason"),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Reject a job."""
        settings = get_settings(data_dir)
        Repository(settings).update_job_status(job_id, "rejected")
        console.print(f"Rejected job {job_id}" + (f": {reason}" if reason else ""))

    @app.command("add")
    def add_cmd(
        url: str = typer.Argument(..., help="Job posting URL"),
        title: str = typer.Option("Unknown", help="Job title"),
        company: str = typer.Option("Unknown", help="Company name"),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Manually add a job by URL."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        repo.init_db()
        listing = JobListing(
            source="manual",
            external_id=None,
            url=url,
            title=title,
            company=company,
            location=None,
            description=None,
            posted_at=None,
        )
        job, created = repo.upsert_listing(listing)
        if created and job:
            console.print(f"[green]Added job {job.id}[/green]")
        else:
            console.print("[yellow]Job already exists (duplicate)[/yellow]")

    @app.command("tailor")
    def tailor_cmd(
        job_id: int = typer.Argument(...),
        data_dir: str | None = data_dir_opt,
    ) -> None:
        """Force re-score and tailor a job."""
        settings = get_settings(data_dir)
        repo = Repository(settings)
        job = repo.get_job(job_id)
        if not job:
            console.print(f"[red]Job {job_id} not found[/red]")
            raise typer.Exit(1)
        profile = json.loads(settings.profile_path.read_text(encoding="utf-8"))
        scoring = score_job(settings, job, profile)
        save_scoring_artifact(settings, job_id, scoring)
        repo.update_job_status(job_id, "scored", fit_score=float(scoring["score"]), scoring_json=scoring)
        tailor_result = tailor_for_job(settings, job, profile)
        ok, errs = validate_tailored_profile(profile, tailor_result.get("tailored_profile", profile))
        if not ok:
            console.print(f"[red]Validation failed:[/red] {errs}")
            raise typer.Exit(1)
        art_dir = save_tailor_artifacts(settings, job_id, tailor_result)
        render_resume_pdf(tailor_result["tailored_profile"], art_dir / "resume_tailored.pdf")
        render_cover_letter_pdf(tailor_result.get("cover_letter", ""), art_dir / "cover_letter.pdf")
        repo.update_job_status(job_id, "pending_approval")
        console.print(f"[green]Tailored job {job_id}[/green] → {art_dir}")
