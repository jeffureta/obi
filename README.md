# Obi — Obsidian OpenMausBot

**Obi** is an OpenMausBot for managing Obsidian vaults across Mac, iPhones, and iPad synced via **iCloud Drive**, backed by the zero-dependency Python CLI `obictl`.

## Features
- **iCloud Drive Vault Discovery & Diagnostics**: Auto-discovers vaults in `~/Library/Mobile Documents/iCloud~md~obsidian/Documents/` and detects `.icloud` evicted placeholders and conflict copies (`obictl doctor`).
- **Sync-Safe Note CRUD**: Atomic writes (`tmp` + `os.replace`), `--dry-run` previews, and soft-delete to `<vault>/.trash/`.
- **Frontmatter, Search & Graph**: Pure-Python YAML frontmatter parser/serializer, full-text + `#tag` + frontmatter search, and `[[wikilink]]` / backlink resolution.
- **Daily Notes & Templates**: Idempotent daily note creation and `{{title}}` / `{{date}}` / `{{time}}` template rendering.

## Installation
```bash
python3 -m venv .venv
.venv/bin/pip install -e . pytest
```

## Testing
```bash
.venv/bin/pytest -q --tb=short
```

## License
MIT
