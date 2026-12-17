"""Full-text search, tag/frontmatter filtering, and wikilink/backlink resolution."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from obictl.notes import list_notes, parse_frontmatter, read_note

WIKILINK_RE = re.compile(r"(?<!!)\[\[([^\]|#]+)(?:#[^\]|]+)?(?:\|[^\]]+)?\]\]")
INLINE_TAG_RE = re.compile(r"(?:^|\s)#([A-Za-z0-9_/-]+)")


def extract_wikilinks(text: str) -> list[str]:
    """Extract unique `[[target]]` note references (excluding `![[embeds]]`)."""
    seen: list[str] = []
    for match in WIKILINK_RE.finditer(text):
        target = match.group(1).strip()
        if target and target not in seen:
            seen.append(target)
    return seen


def _note_has_tag(fm: dict[str, Any], body: str, tag: str) -> bool:
    clean = tag.lstrip("#").lower()
    fm_tags = fm.get("tags", [])
    if isinstance(fm_tags, str):
        fm_tags = [fm_tags]
    if any(str(t).lstrip("#").lower() == clean for t in fm_tags):
        return True
    inline = {m.group(1).lower() for m in INLINE_TAG_RE.finditer(body)}
    return clean in inline


def search_notes(
    vault: Path,
    query: str | None = None,
    tag: str | None = None,
    frontmatter: dict[str, str] | None = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Search notes by substring `query`, `#tag`, and/or frontmatter `key=value`."""
    results: list[dict[str, Any]] = []
    q_lower = query.lower() if query else None

    for meta in list_notes(vault):
        note_path = vault.resolve() / meta["path"]
        content = note_path.read_text(encoding="utf-8")
        fm, body = parse_frontmatter(content)

        if tag and not _note_has_tag(fm, body, tag):
            continue
        if frontmatter:
            if not all(str(fm.get(k, "")).lower() == v.lower() for k, v in frontmatter.items()):
                continue
        if q_lower and q_lower not in content.lower() and q_lower not in meta["path"].lower():
            continue

        snippet = ""
        if q_lower:
            for line in body.splitlines():
                if q_lower in line.lower():
                    snippet = line.strip()[:160]
                    break

        results.append(
            {
                "path": meta["path"],
                "snippet": snippet,
                "frontmatter": fm,
            }
        )
        if len(results) >= limit:
            break

    return results


def get_links(vault: Path, rel_path: str) -> dict[str, Any]:
    """Return outgoing `[[wikilinks]]` and incoming `backlinks` for a note."""
    note = read_note(vault, rel_path)
    outgoing = extract_wikilinks(note["body"])

    target_stem = Path(note["path"]).stem.lower()
    target_no_ext = note["path"][:-3].lower() if note["path"].endswith(".md") else note["path"].lower()

    backlinks: list[str] = []
    for meta in list_notes(vault):
        if meta["path"] == note["path"]:
            continue
        other_text = (vault.resolve() / meta["path"]).read_text(encoding="utf-8")
        other_links = [lnk.lower() for lnk in extract_wikilinks(other_text)]
        if target_stem in other_links or target_no_ext in other_links:
            backlinks.append(meta["path"])

    return {
        "path": note["path"],
        "outgoing": outgoing,
        "backlinks": backlinks,
    }
