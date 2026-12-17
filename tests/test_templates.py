"""Tests for obictl.templates (daily notes and template rendering)."""

from datetime import datetime, timezone
from pathlib import Path

from obictl.notes import create_note, read_note
from obictl.templates import apply_template, get_or_create_daily_note, list_templates


def test_list_and_apply_template(tmp_path: Path):
    create_note(
        tmp_path,
        "Templates/Meeting.md",
        "# {{title}}\nDate: {{date}}\nTime: {{time}}\n",
    )
    templates = list_templates(tmp_path, template_folder="Templates")
    assert templates == ["Templates/Meeting.md"]

    now = datetime(2026, 12, 17, 14, 30, tzinfo=timezone.utc)
    res = apply_template(
        tmp_path,
        template_path="Templates/Meeting.md",
        target_path="Meetings/Sync.md",
        title="Weekly Sync",
        now=now,
    )
    assert res["created"] is True
    content = read_note(tmp_path, "Meetings/Sync.md")["content"]
    assert "# Weekly Sync" in content
    assert "Date: 2026-12-17" in content
    assert "Time: 14:30" in content


def test_get_or_create_daily_note_is_idempotent(tmp_path: Path):
    now = datetime(2026, 12, 17, 9, 0, tzinfo=timezone.utc)
    first = get_or_create_daily_note(tmp_path, folder="Daily", now=now)
    assert first["created"] is True
    assert first["path"] == "Daily/2026-12-17.md"

    second = get_or_create_daily_note(tmp_path, folder="Daily", now=now)
    assert second["created"] is False
    assert second["path"] == "Daily/2026-12-17.md"
