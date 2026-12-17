# Obsidian Technical Guide (iCloud Drive & Cross-Device)

## 1. Vault Anatomy
An Obsidian vault is a local folder containing:
- **Markdown Notes (`.md`)**: Plain UTF-8 text files with optional YAML frontmatter (`---` delimited).
- **`.obsidian/`**: Application configuration directory:
  - `app.json`: Core editor, file, and link settings.
  - `appearance.json`: Theme, base color scheme, and enabled CSS snippets.
  - `core-plugins.json` / `community-plugins.json`: Enabled plugins.
  - `hotkeys.json`: Custom keyboard shortcuts.
  - `workspace.json` / `workspace-mobile.json`: Open tabs and pane layouts.
- **`.trash/`**: Obsidian's native soft-delete folder.

## 2. iCloud Drive Sync Architecture
On macOS, iCloud Drive stores Obsidian vaults at:
```
~/Library/Mobile Documents/iCloud~md~obsidian/Documents/<VaultName>
```
### Common iCloud Issues & Diagnostics
1. **Evicted Files (`.icloud` placeholders):** When macOS "Optimize Mac Storage" is enabled, inactive files may be offloaded to iCloud, leaving `.<filename>.icloud` stubs.
2. **Conflict Copies:** Editing the same note on iPhone/iPad and Mac before iCloud finishes syncing creates `conflicted copy` files.
3. **Atomic Writes:** Writing directly to an open `.md` file can cause iCloud to sync a partial write. `obictl` always writes to a temporary file and atomically swaps it via `os.replace()`.
