from __future__ import annotations

from pathlib import Path
from typing import Any

from jinja2 import Environment, FileSystemLoader, select_autoescape

TEMPLATES_DIR = Path(__file__).resolve().parent.parent.parent / "templates"


def _get_weasyprint_html():
    try:
        from weasyprint import HTML

        return HTML
    except (ImportError, OSError):
        return None


def _env() -> Environment:
    return Environment(
        loader=FileSystemLoader(str(TEMPLATES_DIR)),
        autoescape=select_autoescape(["html"]),
    )


def render_resume_pdf(profile: dict[str, Any], output: Path) -> Path:
    html = _env().get_template("resume.html").render(
        basics=profile.get("basics", {}),
        experience=profile.get("experience", []),
        skills=profile.get("skills", []),
        projects=profile.get("projects", []),
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    HTML = _get_weasyprint_html()
    if HTML is None:
        html_path = output.with_suffix(".html")
        html_path.write_text(html, encoding="utf-8")
        return html_path
    HTML(string=html).write_pdf(str(output))
    return output


def render_cover_letter_pdf(cover_letter: str, output: Path) -> Path:
    html = _env().get_template("cover_letter.html").render(cover_letter=cover_letter)
    output.parent.mkdir(parents=True, exist_ok=True)
    HTML = _get_weasyprint_html()
    if HTML is None:
        html_path = output.with_suffix(".html")
        html_path.write_text(html, encoding="utf-8")
        return html_path
    HTML(string=html).write_pdf(str(output))
    return output
