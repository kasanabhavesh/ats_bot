from __future__ import annotations

import typer

from recruit import __version__
from recruit.commands import apply, discover, doctor, init_cmd, jobs, login, profile, worker

data_dir_option = typer.Option(
    None,
    "--data-dir",
    help="Data directory (default: ~/.recruit)",
    envvar="RECRUIT_DATA_DIR",
)

app = typer.Typer(
    name="recruit",
    help="24/7 job search and apply CLI with human-in-the-loop approval.",
    no_args_is_help=True,
)


def _version_callback(value: bool) -> None:
    if value:
        typer.echo(__version__)
        raise typer.Exit()


@app.callback()
def main(
    data_dir: str | None = data_dir_option,
    version: bool = typer.Option(
        False,
        "--version",
        "-V",
        callback=_version_callback,
        is_eager=True,
    ),
) -> None:
    """Global options apply to subcommands via ctx (passed per command)."""
    pass


init_cmd.register(app, data_dir_option)
doctor.register(app, data_dir_option)
worker.register(app, data_dir_option)
discover.register(app, data_dir_option)
jobs.register(app, data_dir_option)
profile.register(app, data_dir_option)
login.register(app, data_dir_option)
apply.register(app, data_dir_option)


if __name__ == "__main__":
    app()
