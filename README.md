# Product Fieldnotes

A static editorial archive for senior product-management intelligence reports.

## Build

```bash
python scripts/build.py
```

The build validates cited source IDs, renders every JSON edition under `reports/`, updates the latest edition at `index.html`, and rebuilds `archive.html`.

## Content

Add one JSON file per edition under `content/YYYY-MM-DD.json`. Keep images under `assets/images/` and use analytically useful, attributed media only.

## Deployment

GitHub Pages serves the `main` branch from the repository root. Build and verify locally, then commit and push authorized public changes. Scheduler configuration is managed separately.

## Learning editions

Use `edition_type: magazine` with `schema_version: 3` for new issues. Copy the structure in `content/2026-12-27-fieldnotes.json`, not its issue-specific calculator. See [EDITORIAL.md](EDITORIAL.md) for sourcing and publication rules. Legacy v2 learning editions remain supported. Install beautifulsoup4 alongside pytest and Jinja2 for HTML tests.

The complete pilot is `content/2026-09-12-learning.json`, rendered at `reports/2026-09-12-learning.html`. Earlier editions keep their existing schema and URLs.

```bash
.venv/bin/python -m pytest tests/ -q
.venv/bin/python scripts/build.py
```

Research queues, source captures, citation ledgers, and reader context remain under the Git-ignored `private/` directory. Never force-add that directory.
