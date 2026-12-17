"""Note CRUD, soft-delete to `.trash/`, and pure-Python YAML frontmatter helpers."""

from __future__ import annotations

import os
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from obictl.vault import atomic_write_text, safe_vault_path


class NoteError(Exception):
    """Raised on note CRUD or frontmatter errors."""


def _ensure_md(rel_path: str) -> str:
    return rel_path if rel_path.endswith(".md") else f"{rel_path}.md"


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse simple YAML frontmatter (`---` block) into `(data, body)`."""
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return {}, text

    lines = text.splitlines(keepends=True)
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}, text

    fm_lines = lines[1:end_idx]
    body = "".join(lines[end_idx + 1 :])
    data: dict[str, Any] = {}
    current_list_key: str | None = None

    for raw in fm_lines:
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- ") and current_list_key is not None:
            item = stripped[2:].strip().strip("'\"")
            data.setdefault(current_list_key, []).append(item)
            continue
        current_list_key = None
        if ":" not in stripped:
            continue
        key, val = stripped.split(":", 1)
        key = key.strip()
        val = val.strip()
        if val == "":
            data[key] = []
            current_list_key = key
        elif val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            data[key] = (
                [v.strip().strip("'\"") for v in inner.split(",") if v.strip()]
                if inner
                else []
            )
        elif val.lower() in {"true", "false"}:
            data[key] = val.lower() == "true"
        else:
            data[key] = val.strip("'\"")

    return data, body


def serialize_frontmatter(data: dict[str, Any], body: str) -> str:
    """Serialize `(data, body)` back to Markdown with YAML frontmatter."""
    if not data:
        return body
    lines = ["---"]
    for key, val in data.items():
        if isinstance(val, list):
            joined = ", ".join(str(x) for x in val)
            lines.append(f"{key}: [{joined}]")
        elif isinstance(val, bool):
            lines.append(f"{key}: {'true' if val else 'false'}")
        else:
            lines.append(f"{key}: {val}")
    lines.append("---")
    return "\n".join(lines) + "\n" + body


def list_notes(vault: Path, folder: str = "") -> list[dict[str, Any]]:
    """List Markdown notes in `vault` (optionally scoped to `folder`)."""
    base = safe_vault_path(vault, folder) if folder else vault.resolve()
    if not base.exists():
        return []
    results: list[dict[str, Any]] = []
    for root_dir, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d not in {".obsidian", ".trash", ".git"})
        for fname in sorted(files):
            if not fname.endswith(".md"):
                continue
            full = Path(root_dir) / fname
            stat = full.stat()
            results.append(
                {
                    "path": str(full.relative_to(vault.resolve())),
                    "size": stat.st_size,
                    "modified": datetime.fromtimestamp(
                        stat.st_mtime, tz=timezone.utc
                    ).isoformat(),
                }
            )
    results.sort(key=lambda item: item["path"])
    return results


def read_note(vault: Path, rel_path: str) -> dict[str, Any]:
    """Read a note's content and parsed frontmatter."""
    target = safe_vault_path(vault, _ensure_md(rel_path))
    if not target.is_file():
        raise NoteError(f"Note not found: {rel_path}")
    content = target.read_text(encoding="utf-8")
    fm, body = parse_frontmatter(content)
    return {
        "path": str(target.relative_to(vault.resolve())),
        "frontmatter": fm,
        "body": body,
        "content": content,
    }


def create_note(
    vault: Path, rel_path: str, content: str = "", overwrite: bool = False
) -> dict[str, Any]:
    """Create a new note atomically."""
    target = safe_vault_path(vault, _ensure_md(rel_path))
    if target.exists() and not overwrite:
        raise NoteError(f"Note already exists: {rel_path}")
    atomic_write_text(target, content)
    return {
        "path": str(target.relative_to(vault.resolve())),
        "created": True,
        "bytes": len(content.encode("utf-8")),
    }


def update_note(
    vault: Path,
    rel_path: str,
    content: str,
    mode: str = "append",
    dry_run: bool = False,
) -> dict[str, Any]:
    """Update an existing note (`append`, `prepend`, or `replace`)."""
    target = safe_vault_path(vault, _ensure_md(rel_path))
    if not target.is_file():
        raise NoteError(f"Note not found: {rel_path}")
    existing = target.read_text(encoding="utf-8")

    if mode == "append":
        new_content = existing + content
    elif mode == "prepend":
        new_content = content + existing
    elif mode == "replace":
        new_content = content
    else:
        raise NoteError(f"Unsupported update mode: {mode}")

    if not dry_run:
        atomic_write_text(target, new_content)

    return {
        "path": str(target.relative_to(vault.resolve())),
        "mode": mode,
        "dry_run": dry_run,
        "bytes": len(new_content.encode("utf-8")),
    }


def delete_note(vault: Path, rel_path: str, dry_run: bool = False) -> dict[str, Any]:
    """Soft-delete a note by moving it into `<vault>/.trash/`."""
    resolved_vault = vault.resolve()
    target = safe_vault_path(resolved_vault, _ensure_md(rel_path))
    if not target.is_file():
        raise NoteError(f"Note not found: {rel_path}")

    rel = target.relative_to(resolved_vault)
    trash_dest = resolved_vault / ".trash" / rel
    if trash_dest.exists():
        stamp = datetime.now(tz=timezone.utc).strftime("%Y%m%dT%H%M%S%f")
        trash_dest = trash_dest.with_name(f"{trash_dest.stem}.{stamp}{trash_dest.suffix}")

    if not dry_run:
        trash_dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(target), str(trash_dest))

    return {
        "path": str(rel),
        "trashed_to": str(trash_dest),
        "dry_run": dry_run,
    }


def get_frontmatter(vault: Path, rel_path: str) -> dict[str, Any]:
    """Return parsed frontmatter for a note."""
    note = read_note(vault, rel_path)
    return {"path": note["path"], "frontmatter": note["frontmatter"]}


def set_frontmatter(vault: Path, rel_path: str, key: str, value: Any) -> dict[str, Any]:
    """Set a frontmatter key on a note and write atomically."""
    note = read_note(vault, rel_path)
    fm = dict(note["frontmatter"])
    fm[key] = value
    updated = serialize_frontmatter(fm, note["body"])
    target = safe_vault_path(vault, note["path"])
    atomic_write_text(target, updated)
    return {"path": note["path"], "frontmatter": fm}
