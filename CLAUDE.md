# CLAUDE.md

## Build / Test / Lint

```bash
# Install dependencies
pip install -r requirements.txt

# Run all tests
python -m tests.test_deduplication
python -m tests.test_embed_builder
python -m tests.test_math_filter

# CLI usage
python -m app.main init-db
python -m app.main add-author --name "Name" --query 'au:"First Last"'
python -m app.main list-authors
python -m app.main preview
python -m app.main check-once --dry-run
python -m app.main test-embed
python -m app.main run               # daemon mode
```

There is no linter/formatter configured. Only add one if asked.

## Code Style

- Python 3.9+, no type annotation requirements
- Use `logging.getLogger(__name__)` per module
- Database operations use `get_connection(path)` / close in `finally`
- All times stored as ISO 8601 UTC strings
- Config loaded from `.env` via `python-dotenv` in `app/config.py` — never hardcode secrets

## Architecture

```
scheduler → arxiv_client → math_filter → sqlite_dedup → discord_webhook
```

| Module | Responsibility |
|--------|---------------|
| `main.py` | CLI (argparse subcommands), entry point |
| `config.py` | .env loading, typed config accessors |
| `models.py` | `Author` and `Paper` dataclasses with `base_id`/`version_number` properties |
| `db.py` | SQLite schema, CRUD for authors/papers, dedup resolution |
| `arxiv_client.py` | Atom feed parsing (feedparser) + arXiv API queries (requests), math category filter |
| `embed_builder.py` | Discord embed dict from Paper (300-char abstract truncation) |
| `discord_webhook.py` | POST to Discord webhook, handles 429 rate limits |
| `monitor.py` | Orchestrates check cycle: fetch → filter → dedupe → notify |
| `scheduler.py` | Continuous loop with `CHECK_INTERVAL_HOURS`, SIGINT/SIGTERM shutdown |

## Database

Two tables in SQLite:
- `monitored_authors` — one row per tracked author (feed_url or author_query)
- `papers` — arxiv_id is primary key; `notified_at` tracks whether a notification was sent

Dedup key is the canonical arXiv base ID (without version suffix). Version updates (v1→v2) are skipped by default.

## Testing Notes

Tests use temporary SQLite databases (`tempfile.NamedTemporaryFile`) — no external setup needed.
Tests modify `sys.path` to import from `app/` without pip installing the package.

## Adding a New Feature

1. Identify which module owns the responsibility
2. Follow existing patterns (dataclasses, logging, connection handling)
3. Add tests in `tests/`
4. Run all three test scripts to verify nothing broke
5. If a new CLI command is needed, add it to `main.py`
