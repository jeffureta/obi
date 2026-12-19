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

## Usage

Use `obictl` to inspect your iCloud-synced Obsidian vault and preview note changes safely before writing:

```bash
# Check vault discovery, .icloud evicted placeholders, and conflict copies
.venv/bin/obictl doctor

# Inspect available commands and flags
.venv/bin/obictl --help
```

## Testing
```bash
.venv/bin/pytest -q --tb=short
```

## License
MIT

## Contributing & Security
- Contributions are welcome—see [CONTRIBUTING.md](CONTRIBUTING.md).
- To report a security issue privately, see [SECURITY.md](SECURITY.md).

<!-- kat:coffee:start -->
### ☕ Buy Me a Coffee

- [Stripe](https://buy.stripe.com/fZu5kD4IrgmI6ss2Jt0Ba00)
- [PayPal](https://paypal.me/jeffureta)
<!-- kat:coffee:end -->
