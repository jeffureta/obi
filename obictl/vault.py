"""Vault discovery, path safety, atomic writes, and iCloud Drive diagnostics."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any

ICLOUD_OBSIDIAN_ROOT = (
    Path.home() / "Library" / "Mobile Documents" / "iCloud~md~obsidian" / "Documents"
)


class VaultError(Exception):
    """Raised when vault resolution or path safety checks fail."""


def discover_vaults(root: Path | None = None) -> list[dict[str, str]]:
    """Return Obsidian vaults (directories containing `.obsidian/`) under `root`."""
    base = root or ICLOUD_OBSIDIAN_ROOT
    if not base.exists() or not base.is_dir():
        return []
    vaults: list[dict[str, str]] = []
    for entry in sorted(base.iterdir(), key=lambda p: p.name.lower()):
        if entry.is_dir() and (entry / ".obsidian").is_dir():
            vaults.append({"name": entry.name, "path": str(entry.resolve())})
    return vaults


def resolve_vault(explicit: str | None = None) -> Path:
    """Resolve the active vault path from `--vault`, `OBI_VAULT_PATH`, or iCloud discovery."""
    if explicit:
        path = Path(explicit).expanduser().resolve()
        if not path.is_dir():
            raise VaultError(f"Vault path does not exist: {path}")
        return path

    env_path = os.environ.get("OBI_VAULT_PATH")
    if env_path:
        path = Path(env_path).expanduser().resolve()
        if not path.is_dir():
            raise VaultError(f"OBI_VAULT_PATH does not exist: {path}")
        return path

    discovered = discover_vaults()
    if len(discovered) == 1:
        return Path(discovered[0]["path"])
    if len(discovered) > 1:
        names = ", ".join(v["name"] for v in discovered)
        raise VaultError(
            f"Multiple iCloud vaults found ({names}). Specify --vault or OBI_VAULT_PATH."
        )
    raise VaultError(
        "No Obsidian vault found. Specify --vault, set OBI_VAULT_PATH, or ensure iCloud Drive is synced."
    )


def safe_vault_path(vault: Path, rel_path: str) -> Path:
    """Resolve `rel_path` inside `vault`, rejecting absolute paths or `..` traversal."""
    candidate = Path(rel_path)
    if candidate.is_absolute():
        raise VaultError(f"Absolute paths are not allowed: {rel_path}")
    resolved_vault = vault.resolve()
    resolved_target = (resolved_vault / candidate).resolve()
    try:
        resolved_target.relative_to(resolved_vault)
    except ValueError as exc:
        raise VaultError(f"Path escapes vault root: {rel_path}") from exc
    return resolved_target


def atomic_write_text(target: Path, content: str, encoding: str = "utf-8") -> None:
    """Atomically write `content` to `target` using a temp file and `os.replace`."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=f".{target.name}.", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding=encoding) as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, target)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def diagnose_vault(vault: Path) -> dict[str, Any]:
    """Inspect a vault for iCloud evicted `.icloud` placeholders and conflict copies."""
    evicted: list[str] = []
    conflicts: list[str] = []
    note_count = 0

    for root_dir, dirs, files in os.walk(vault):
        dirs[:] = [d for d in dirs if d not in {".obsidian", ".trash", ".git"}]
        for filename in files:
            full = Path(root_dir) / filename
            rel = str(full.relative_to(vault))
            if filename.endswith(".icloud"):
                evicted.append(rel)
            elif filename.endswith(".md"):
                note_count += 1
                if "conflicted copy" in filename.lower():
                    conflicts.append(rel)

    return {
        "vault": str(vault),
        "has_obsidian_dir": (vault / ".obsidian").is_dir(),
        "note_count": note_count,
        "evicted_icloud_files": sorted(evicted),
        "conflict_files": sorted(conflicts),
        "healthy": len(evicted) == 0 and len(conflicts) == 0,
    }
