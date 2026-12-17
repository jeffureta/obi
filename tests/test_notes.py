"""Tests for obictl.notes (CRUD, soft-delete to .trash/, frontmatter)."""

from pathlib import Path
import pytest

from obictl.notes import (
    NoteError,
    create_note,
    delete_note,
    get_frontmatter,
    list_notes,
    read_note,
    set_frontmatter,
    update_note,
)


def test_create_read_list_notes(tmp_path: Path):
    create_note(tmp_path, "Projects/Alpha.md", "# Alpha\nInitial\n")
    create_note(tmp_path, "Inbox.md", "# Inbox\n")

    notes = list_notes(tmp_path)
    assert [n["path"] for n in notes] == ["Inbox.md", "Projects/Alpha.md"]

    data = read_note(tmp_path, "Projects/Alpha.md")
    assert data["content"] == "# Alpha\nInitial\n"

    with pytest.raises(NoteError):
        create_note(tmp_path, "Inbox.md", "duplicate")


def test_update_note_modes_and_dry_run(tmp_path: Path):
    create_note(tmp_path, "Log.md", "Line 1\n")

    update_note(tmp_path, "Log.md", "Line 2\n", mode="append")
    assert read_note(tmp_path, "Log.md")["content"] == "Line 1\nLine 2\n"

    update_note(tmp_path, "Log.md", "Header\n", mode="prepend")
    assert read_note(tmp_path, "Log.md")["content"] == "Header\nLine 1\nLine 2\n"

    dry = update_note(tmp_path, "Log.md", "Replaced\n", mode="replace", dry_run=True)
    assert dry["dry_run"] is True
    assert read_note(tmp_path, "Log.md")["content"] == "Header\nLine 1\nLine 2\n"

    update_note(tmp_path, "Log.md", "Replaced\n", mode="replace")
    assert read_note(tmp_path, "Log.md")["content"] == "Replaced\n"


def test_delete_note_soft_deletes_to_trash_with_collision_handling(tmp_path: Path):
    create_note(tmp_path, "Sub/Temp.md", "v1")
    dry = delete_note(tmp_path, "Sub/Temp.md", dry_run=True)
    assert dry["dry_run"] is True
    assert (tmp_path / "Sub/Temp.md").exists()

    res1 = delete_note(tmp_path, "Sub/Temp.md")
    assert not (tmp_path / "Sub/Temp.md").exists()
    assert Path(res1["trashed_to"]).exists()

    create_note(tmp_path, "Sub/Temp.md", "v2")
    res2 = delete_note(tmp_path, "Sub/Temp.md")
    assert res1["trashed_to"] != res2["trashed_to"]
    assert Path(res2["trashed_to"]).exists()


def test_frontmatter_get_and_set(tmp_path: Path):
    create_note(
        tmp_path,
        "Meta.md",
        "---\ntitle: Hello\ntags: [a, b]\n---\nBody text\n",
    )
    fm = get_frontmatter(tmp_path, "Meta.md")
    assert fm["frontmatter"]["title"] == "Hello"
    assert fm["frontmatter"]["tags"] == ["a", "b"]

    set_frontmatter(tmp_path, "Meta.md", "status", "done")
    fm2 = get_frontmatter(tmp_path, "Meta.md")
    assert fm2["frontmatter"]["status"] == "done"
    assert "Body text" in read_note(tmp_path, "Meta.md")["content"]
