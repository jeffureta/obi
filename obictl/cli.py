"""CLI entrypoint for `obictl`."""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any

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
from obictl.search import get_links, search_notes
from obictl.templates import apply_template, get_or_create_daily_note, list_templates
from obictl.vault import VaultError, diagnose_vault, discover_vaults, resolve_vault


def _emit(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2))
    else:
        print(json.dumps(payload, indent=2))


def build_parser() -> argparse.ArgumentParser:
    """Build the `obictl` argument parser."""
    parser = argparse.ArgumentParser(prog="obictl", description="Obi Obsidian Vault CLI")
    parser.add_argument("--vault", help="Explicit path to an Obsidian vault")
    parser.add_argument("--json", action="store_true", help="Emit structured JSON output")

    sub = parser.add_subparsers(dest="command", required=True)

    # vault
    vault_p = sub.add_parser("vault", help="Vault discovery commands")
    vault_sub = vault_p.add_subparsers(dest="vault_cmd", required=True)
    vault_sub.add_parser("list", help="List iCloud Drive Obsidian vaults")

    # doctor
    sub.add_parser("doctor", help="Diagnose vault health and iCloud sync status")

    # note
    note_p = sub.add_parser("note", help="Note CRUD operations")
    note_sub = note_p.add_subparsers(dest="note_cmd", required=True)

    n_list = note_sub.add_parser("list", help="List notes")
    n_list.add_argument("--folder", default="", help="Optional subfolder")

    n_read = note_sub.add_parser("read", help="Read a note")
    n_read.add_argument("path", help="Relative note path")

    n_create = note_sub.add_parser("create", help="Create a note")
    n_create.add_argument("path", help="Relative note path")
    n_create.add_argument("--content", default="", help="Note content")
    n_create.add_argument("--overwrite", action="store_true", help="Overwrite if exists")

    n_update = note_sub.add_parser("update", help="Update a note")
    n_update.add_argument("path", help="Relative note path")
    n_update.add_argument("--content", required=True, help="Content to apply")
    n_update.add_argument(
        "--mode", choices=["append", "prepend", "replace"], default="append"
    )
    n_update.add_argument("--dry-run", action="store_true", help="Preview without writing")

    n_del = note_sub.add_parser("delete", help="Soft-delete a note to .trash/")
    n_del.add_argument("path", help="Relative note path")
    n_del.add_argument("--dry-run", action="store_true", help="Preview without deleting")

    # frontmatter
    fm_p = sub.add_parser("frontmatter", help="Frontmatter operations")
    fm_sub = fm_p.add_subparsers(dest="fm_cmd", required=True)
    fm_get = fm_sub.add_parser("get", help="Get frontmatter")
    fm_get.add_argument("path", help="Relative note path")
    fm_set = fm_sub.add_parser("set", help="Set frontmatter key")
    fm_set.add_argument("path", help="Relative note path")
    fm_set.add_argument("key", help="Frontmatter key")
    fm_set.add_argument("value", help="Frontmatter value")

    # search
    s_p = sub.add_parser("search", help="Search notes")
    s_p.add_argument("--query", help="Substring query")
    s_p.add_argument("--tag", help="Tag filter (without or with #)")
    s_p.add_argument("--frontmatter", action="append", default=[], help="key=value filter")
    s_p.add_argument("--limit", type=int, default=50, help="Max results")

    # links
    l_p = sub.add_parser("links", help="Show outgoing wikilinks and incoming backlinks")
    l_p.add_argument("path", help="Relative note path")

    # daily
    d_p = sub.add_parser("daily", help="Get or create today's daily note")
    d_p.add_argument("--folder", default="Daily", help="Daily notes folder")
    d_p.add_argument("--date", dest="date_str", help="Override date (YYYY-MM-DD)")

    # template
    t_p = sub.add_parser("template", help="Template operations")
    t_sub = t_p.add_subparsers(dest="tpl_cmd", required=True)
    t_list = t_sub.add_parser("list", help="List templates")
    t_list.add_argument("--folder", default="Templates", help="Templates folder")
    t_apply = t_sub.add_parser("apply", help="Apply a template to a new note")
    t_apply.add_argument("template_path", help="Relative template path")
    t_apply.add_argument("target_path", help="Relative target note path")
    t_apply.add_argument("--title", help="Optional title override")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Run `obictl` CLI and return exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        if args.command == "vault" and args.vault_cmd == "list":
            data = {"vaults": discover_vaults()}
            _emit({"ok": True, "data": data}, args.json)
            return 0

        vault = resolve_vault(args.vault)

        if args.command == "doctor":
            data = diagnose_vault(vault)
        elif args.command == "note":
            if args.note_cmd == "list":
                data = {"notes": list_notes(vault, folder=args.folder)}
            elif args.note_cmd == "read":
                data = read_note(vault, args.path)
            elif args.note_cmd == "create":
                data = create_note(vault, args.path, args.content, overwrite=args.overwrite)
            elif args.note_cmd == "update":
                data = update_note(
                    vault, args.path, args.content, mode=args.mode, dry_run=args.dry_run
                )
            elif args.note_cmd == "delete":
                data = delete_note(vault, args.path, dry_run=args.dry_run)
            else:
                raise NoteError(f"Unknown note command: {args.note_cmd}")
        elif args.command == "frontmatter":
            if args.fm_cmd == "get":
                data = get_frontmatter(vault, args.path)
            elif args.fm_cmd == "set":
                data = set_frontmatter(vault, args.path, args.key, args.value)
            else:
                raise NoteError(f"Unknown frontmatter command: {args.fm_cmd}")
        elif args.command == "search":
            fm_filter: dict[str, str] = {}
            for item in args.frontmatter:
                if "=" in item:
                    k, v = item.split("=", 1)
                    fm_filter[k.strip()] = v.strip()
            results = search_notes(
                vault,
                query=args.query,
                tag=args.tag,
                frontmatter=fm_filter or None,
                limit=args.limit,
            )
            data = {"results": results}
        elif args.command == "links":
            data = get_links(vault, args.path)
        elif args.command == "daily":
            data = get_or_create_daily_note(
                vault, folder=args.folder, date_str=args.date_str
            )
        elif args.command == "template":
            if args.tpl_cmd == "list":
                data = {"templates": list_templates(vault, template_folder=args.folder)}
            elif args.tpl_cmd == "apply":
                data = apply_template(
                    vault, args.template_path, args.target_path, title=args.title
                )
            else:
                raise NoteError(f"Unknown template command: {args.tpl_cmd}")
        else:
            raise VaultError(f"Unknown command: {args.command}")

        _emit({"ok": True, "data": data}, args.json)
        return 0
    except (VaultError, NoteError, OSError) as exc:
        _emit({"ok": False, "error": str(exc)}, args.json)
        return 1


if __name__ == "__main__":
    sys.exit(main())
