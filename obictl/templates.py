"""Daily note resolution and template rendering (`{{title}}`, `{{date}}`, `{{time}}`)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from obictl.notes import create_note, list_notes, read_note


def render_template(text: str, title: str, now: datetime | None = None) -> str:
    """Substitute Obsidian-style `{{title}}`, `{{date}}`, and `{{time}}` placeholders."""
    ts = now or datetime.now()
    return (
        text.replace("{{title}}", title)
        .replace("{{date}}", ts.strftime("%Y-%m-%d"))
        .replace("{{time}}", ts.strftime("%H:%M"))
    )


def list_templates(vault: Path, template_folder: str = "Templates") -> list[str]:
    """List template note paths inside `template_folder`."""
    return [n["path"] for n in list_notes(vault, folder=template_folder)]


def apply_template(
    vault: Path,
    template_path: str,
    target_path: str,
    title: str | None = None,
    now: datetime | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """Render `template_path` and create `target_path` atomically."""
    tpl = read_note(vault, template_path)
    resolved_title = title or Path(target_path).stem
    rendered = render_template(tpl["content"], resolved_title, now=now)
    return create_note(vault, target_path, rendered, overwrite=overwrite)


def get_or_create_daily_note(
    vault: Path,
    folder: str = "Daily",
    date_str: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Return or create today's daily note (`<folder>/YYYY-MM-DD.md`)."""
    ts = now or datetime.now()
    day = date_str or ts.strftime("%Y-%m-%d")
    rel = f"{folder.strip('/')}/{day}.md" if folder else f"{day}.md"

    try:
        existing = read_note(vault, rel)
        return {
            "path": existing["path"],
            "created": False,
            "content": existing["content"],
        }
    except Exception:
        initial = f"# {day}\n\n"
        created = create_note(vault, rel, initial)
        return {
            "path": created["path"],
            "created": True,
            "content": initial,
        }
