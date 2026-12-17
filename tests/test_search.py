"""Tests for obictl.search (full-text, tags, frontmatter, wikilinks, backlinks)."""

from pathlib import Path

from obictl.notes import create_note
from obictl.search import extract_wikilinks, get_links, search_notes


def test_extract_wikilinks_handles_aliases_and_headings():
    text = "See [[Project Alpha|Alpha]] and [[Daily/2026-12-17#Tasks]] and ![[diagram.png]]."
    links = extract_wikilinks(text)
    assert links == ["Project Alpha", "Daily/2026-12-17"]


def test_search_notes_by_query_tag_and_frontmatter(tmp_path: Path):
    create_note(
        tmp_path,
        "A.md",
        "---\nstatus: active\ntags: [work]\n---\nMeeting with #obsidian team.\n",
    )
    create_note(
        tmp_path,
        "B.md",
        "---\nstatus: archived\n---\nOld note about #obsidian.\n",
    )

    res_q = search_notes(tmp_path, query="meeting")
    assert [r["path"] for r in res_q] == ["A.md"]

    res_tag = search_notes(tmp_path, tag="obsidian")
    assert [r["path"] for r in res_tag] == ["A.md", "B.md"]

    res_fm = search_notes(tmp_path, frontmatter={"status": "active"})
    assert [r["path"] for r in res_fm] == ["A.md"]


def test_get_links_returns_outgoing_and_incoming_backlinks(tmp_path: Path):
    create_note(tmp_path, "Hub.md", "Links to [[Leaf]] and [[Missing]].\n")
    create_note(tmp_path, "Leaf.md", "Back to [[Hub|Main Hub]].\n")

    info = get_links(tmp_path, "Hub.md")
    assert info["outgoing"] == ["Leaf", "Missing"]
    assert info["backlinks"] == ["Leaf.md"]
