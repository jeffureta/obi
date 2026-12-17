"""End-to-end CLI contract tests for `obictl`."""

import json
from pathlib import Path

from obictl.cli import main


def test_cli_note_lifecycle_json(tmp_path: Path, capsys):
    vault = tmp_path / "Vault"
    (vault / ".obsidian").mkdir(parents=True)

    rc = main(["--vault", str(vault), "--json", "note", "create", "Hello.md", "--content", "# Hi\n"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True
    assert out["data"]["path"] == "Hello.md"

    rc = main(["--vault", str(vault), "--json", "note", "read", "Hello.md"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["data"]["content"] == "# Hi\n"

    rc = main(["--vault", str(vault), "--json", "search", "--query", "Hi"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert len(out["data"]["results"]) == 1

    rc = main(["--vault", str(vault), "--json", "doctor"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["data"]["healthy"] is True


def test_cli_returns_nonzero_json_error_on_missing_note(tmp_path: Path, capsys):
    vault = tmp_path / "Vault"
    (vault / ".obsidian").mkdir(parents=True)

    rc = main(["--vault", str(vault), "--json", "note", "read", "Missing.md"])
    assert rc == 1
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is False
    assert "not found" in out["error"].lower()
