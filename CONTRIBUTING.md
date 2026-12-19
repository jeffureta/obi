# Contributing to `obi`

Thank you for helping improve `obi`!

## Development Setup

1. Fork the repository and create a feature branch.
2. Install dependencies:
   ```bash
   python3 -m venv .venv && .venv/bin/pip install -e . pytest
   ```
3. Run the test suite before opening a pull request:
   ```bash
   .venv/bin/pytest -q --tb=short
   ```

## Guidelines

- **Sync-Safe Writes:** Keep file mutations atomic (`tmp` + `os.replace`), support `--dry-run` previews, and soft-delete to `.trash/`.
- **No Personal Vault Data:** Never commit real notes, vault paths, or iCloud metadata.
- **Zero Runtime Dependencies:** Keep `obictl` pure Python standard library.
