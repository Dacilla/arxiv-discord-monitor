# arXiv to Discord Monitor

A lightweight Python service that monitors arXiv for new publications by specific authors and posts them to a Discord channel via webhook. Designed for bare-metal Linux deployment (VPS, Raspberry Pi, home server) but works anywhere Python runs.

## Features

- Monitors arXiv using official **Atom feeds** (author-disambiguated) or the **arXiv API** (author name search)
- Filters to **math categories only** by default (configurable)
- Posts to Discord via **webhook embeds** with title, authors, categories, abstract excerpt, and links
- **SQLite-backed deduplication** — new papers notify once, repeat runs produce no spam
- Respects arXiv rate limits — **polls daily**, not minute-by-minute
- Runs as a **long-lived daemon** with a configurable check interval, or as a **one-shot command**

## Quick Start

```bash
# Clone and set up
git clone https://github.com/Dacilla/arxiv-discord-monitor.git
cd arxiv-discord-monitor
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure
cp .env.example .env
# Edit .env — add your Discord webhook URL

# Initialize the database
python -m app.main init-db

# Add an author (choose one method)
python -m app.main add-author --name "Author Name" --feed-url "https://arxiv.org/a/identifier.atom2"
python -m app.main add-author --name "Author Name" --query 'au:"First Last"'

# Preview papers (no notifications sent)
python -m app.main preview

# Run one check cycle (sends notifications for new papers)
python -m app.main check-once

# Or run continuously (recommended for production)
python -m app.main run
```

## Commands

| Command | Description |
|---------|-------------|
| `init-db` | Create the SQLite database and tables |
| `add-author` | Register a new monitored author |
| `list-authors` | Show all monitored authors |
| `preview` | Show new papers without sending notifications |
| `check-once` | Run one full check cycle (fetch + notify) |
| `check-once --dry-run` | Preview notifications without sending |
| `run` | Run continuously on a configurable interval |
| `test-embed` | Print a sample Discord embed JSON |

All commands accept `--db-path` to override the database location.

## Adding Authors

### Preferred: Atom Feed (author-disambiguated)

If the author has a public arXiv author identifier, use their Atom feed:

```bash
python -m app.main add-author --name "Name" --feed-url "https://arxiv.org/a/example.atom2"
```

You can find this URL on the author's arXiv user page (e.g., `https://arxiv.org/a/gossow_f_1.html`).

### Fallback: API Search

If no author identifier is available, query by name:

```bash
python -m app.main add-author --name "Name" --query 'au:"First Last"'
```

The monitor queries `export.arxiv.org/api/query` with `sortBy=submittedDate` and fetches the 10 most recent results.

## Configuration

All settings are in `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `DISCORD_WEBHOOK_URL` | *(required)* | Your Discord webhook URL |
| `DATABASE_PATH` | `./data/arxiv-monitor.sqlite3` | SQLite database path |
| `CHECK_INTERVAL_HOURS` | `24` | Hours between checks in daemon mode |
| `FILTER_MATH_ONLY` | `true` | Only post papers with math.* or math-* categories |
| `NOTIFY_ON_NEW_VERSIONS` | `false` | Whether to re-notify on paper version updates |
| `LOG_LEVEL` | `INFO` | Python logging level |

## Deduplication

Papers are identified by their canonical arXiv ID (e.g., `2505.12345`). The version suffix (`v1`, `v2`) is tracked separately.

- **New base IDs** are always notified on first encounter
- **Version updates** (v1 → v2) are ignored unless `NOTIFY_ON_NEW_VERSIONS=true`
- Running `check-once` twice produces no duplicate notifications
- Existing papers detected at first startup will be posted once, then never again

## Deployment (Linux / systemd)

```bash
# Copy service files
sudo cp systemd/arxiv-monitor.service /etc/systemd/system/
sudo cp systemd/arxiv-monitor.timer   /etc/systemd/system/

# Edit the service file to set your username and paths
sudo nano /etc/systemd/system/arxiv-monitor.service

# Enable and start
sudo systemctl daemon-reload
sudo systemctl enable arxiv-monitor.timer
sudo systemctl start arxiv-monitor.timer
```

Two options are provided:
- **`arxiv-monitor.service`** + **`arxiv-monitor.timer`** — systemd handles the schedule; the timer triggers the service daily. This is more robust than the internal loop.
- **`arxiv-monitor.service`** alone — the internal scheduler loop handles timing. Use this if you prefer a long-running process.

## Project Structure

```
arxiv-discord-monitor/
  app/
    main.py              # CLI entry point
    config.py            # Environment variable loading
    models.py            # Author and Paper dataclasses
    db.py                # SQLite schema, CRUD, dedup logic
    arxiv_client.py      # Atom feed parser + arXiv API client + math filter
    embed_builder.py     # Discord embed formatting
    discord_webhook.py   # Webhook sender with rate-limit handling
    monitor.py           # Fetch → filter → dedupe → notify orchestration
    scheduler.py         # Continuous polling loop
  tests/
    test_deduplication.py
    test_embed_builder.py
    test_math_filter.py
  data/                  # SQLite database (gitignored)
  systemd/               # Linux service and timer units
  .env.example
  requirements.txt
```

## Data Flow

```
scheduler → arxiv_client → math_filter → sqlite_dedup → discord_webhook
```

## Rate Limits & Etiquette

- Polls **once per day** by default (configurable)
- Uses a single HTTP request per check cycle
- Does not scrape arXiv HTML pages
- Does not download or rehost PDFs
- Respects arXiv API guidelines

## Dependencies

- Python 3.9+
- `feedparser` — Atom/RSS feed parsing
- `requests` — HTTP client
- `python-dotenv` — .env file loading

## License

MIT
