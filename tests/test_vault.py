"""Tests for obictl.vault (discovery, path safety, atomic writes, iCloud diagnostics)."""

from pathlib import Path
import pytest

from obictl.vault import (
    VaultError,
    atomic_write_text,
    diagnose_vault,
    discover_vaults,
    resolve_vault,
    safe_vault_path,
)


def test_discover_vaults_finds_obsidian_dirs(tmp_path: Path):
    icloud_root = tmp_path / "iCloud~md~obsidian" / "Documents"
    v1 = icloud_root / "Personal"
    (v1 / ".obsidian").mkdir(parents=True)
    v2 = icloud_root / "Work"
    (v2 / ".obsidian").mkdir(parents=True)
    (icloud_root / "NotAVault").mkdir(parents=True)

    found = discover_vaults(icloud_root)
    names = [v["name"] for v in found]
    assert names == ["Personal", "Work"]


def test_resolve_vault_prefers_explicit_then_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    v_explicit = tmp_path / "Explicit"
    v_explicit.mkdir()
    v_env = tmp_path / "EnvVault"
    v_env.mkdir()

    monkeypatch.setenv("OBI_VAULT_PATH", str(v_env))
    assert resolve_vault(str(v_explicit)) == v_explicit.resolve()
    assert resolve_vault(None) == v_env.resolve()


def test_safe_vault_path_blocks_traversal(tmp_path: Path):
    vault = tmp_path / "Vault"
    vault.mkdir()
    with pytest.raises(VaultError):
        safe_vault_path(vault, "../outside.md")
    with pytest.raises(VaultError):
        safe_vault_path(vault, "/etc/passwd")

    ok = safe_vault_path(vault, "folder/note.md")
    assert ok == (vault / "folder" / "note.md").resolve()


def test_atomic_write_text_creates_parents_and_writes(tmp_path: Path):
    target = tmp_path / "sub" / "note.md"
    atomic_write_text(target, "# Hello\n")
    assert target.read_text(encoding="utf-8") == "# Hello\n"


def test_diagnose_vault_detects_icloud_evicted_and_conflicts(tmp_path: Path):
    vault = tmp_path / "Vault"
    (vault / ".obsidian").mkdir(parents=True)
    (vault / "ok.md").write_text("# OK\n", encoding="utf-8")
    (vault / ".evicted.md.icloud").write_text("placeholder", encoding="utf-8")
    (vault / "note (iPhone's conflicted copy).md").write_text("conflict", encoding="utf-8")

    report = diagnose_vault(vault)
    assert report["note_count"] == 2
    assert len(report["evicted_icloud_files"]) == 1
    assert len(report["conflict_files"]) == 1
    assert report["healthy"] is False
