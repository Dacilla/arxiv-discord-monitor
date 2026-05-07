import argparse
import logging
import sys

from app.config import (
    DISCORD_WEBHOOK_URL,
    resolve_db_path,
    setup_logging,
)
from app.db import init_db, add_author, list_authors
from app.models import Author
from app.monitor import check_once, preview
from app.scheduler import run_loop
from app.embed_builder import build_embed

logger = logging.getLogger("main")


def cmd_init_db(args):
    db_path = args.db_path or resolve_db_path()
    init_db(db_path)
    print(f"Database initialised at {db_path}")


def cmd_add_author(args):
    db_path = args.db_path or resolve_db_path()
    author = Author(
        display_name=args.name,
        feed_url=args.feed_url or None,
        author_identifier=args.author_id or None,
        orcid=args.orcid or None,
        author_query=args.query or None,
        enabled=not args.disabled,
    )

    if not any([author.feed_url, author.author_query]):
        print("Error: at least one of --feed-url or --query must be provided.", file=sys.stderr)
        sys.exit(1)

    author_id = add_author(author, db_path=db_path)
    print(f"Author added with ID {author_id}: {author.display_name}")


def cmd_list_authors(args):
    db_path = args.db_path or resolve_db_path()
    authors = list_authors(db_path)
    if not authors:
        print("No monitored authors configured.")
        return

    print(f"{'ID':<5} {'Name':<25} {'Enabled':<8} {'Feed/Query'}")
    print("-" * 70)
    for a in authors:
        source = a.feed_url or a.author_query or "—"
        print(f"{a.id:<5} {a.display_name:<25} {'Yes' if a.enabled else 'No':<8} {source}")


def cmd_preview(args):
    db_path = args.db_path or resolve_db_path()
    if not DISCORD_WEBHOOK_URL:
        print("Warning: DISCORD_WEBHOOK_URL not set — webhook will be skipped.")
    results = preview(db_path=db_path)

    total_new = 0
    for name, papers in results.items():
        print(f"\n{name}: {len(papers)} new papers")
        for p in papers:
            print(f"  [{p.base_id}] {p.title}")
            print(f"    Authors: {p.authors}")
            print(f"    Category: {p.primary_category}  |  Published: {p.published_at}")
            summary = (p.summary or "")[:120]
            if summary:
                print(f"    Abstract: {summary}...")
            total_new += 1

    print(f"\nTotal new papers: {total_new}")


def cmd_check_once(args):
    db_path = args.db_path or resolve_db_path()
    if not args.dry_run and not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL not set. Use --dry-run to preview.", file=sys.stderr)
        sys.exit(1)

    results = check_once(db_path=db_path, dry_run=args.dry_run)

    total = sum(len(v) for v in results.values())
    mode = "Dry-run: would have sent" if args.dry_run else "Sent"
    print(f"\n{mode} {total} notifications.")

    for name, papers in results.items():
        for p in papers:
            print(f"  [{p.base_id}] {p.title}")


def cmd_run(args):
    db_path = args.db_path or resolve_db_path()
    if not DISCORD_WEBHOOK_URL:
        print("Error: DISCORD_WEBHOOK_URL not set. Cannot run in daemon mode.", file=sys.stderr)
        sys.exit(1)

    run_loop(db_path=db_path)


def cmd_test_embed(args):
    from app.models import Paper
    paper = Paper(
        arxiv_id="2505.12345v1",
        version="1",
        title="On the Cohomology of Moduli Spaces",
        authors="First Author, Second Author, Third Author",
        summary="We study the cohomology of moduli spaces of vector bundles on smooth projective curves. Using techniques from derived algebraic geometry, we establish new vanishing theorems and compute the full cohomology ring in several cases of interest.",
        primary_category="math.AG",
        categories="math.AG, math.RT",
        published_at="2026-05-01",
        abstract_url="https://arxiv.org/abs/2505.12345",
        pdf_url="https://arxiv.org/pdf/2505.12345",
    )
    embed = build_embed(paper)
    payload = {"embeds": [embed]}
    import json
    print(json.dumps(payload, indent=2))


def main():
    setup_logging()

    parser = argparse.ArgumentParser(
        description="arXiv-to-Discord Friend Paper Monitor"
    )
    parser.add_argument(
        "--db-path",
        default=None,
        help="Override database path (default from DATABASE_PATH env var)",
    )

    sub = parser.add_subparsers(dest="command", help="Available commands")
    sub.required = True

    p_init = sub.add_parser("init-db", help="Initialise the SQLite database")

    p_add = sub.add_parser("add-author", help="Add a monitored author")
    p_add.add_argument("--name", required=True, help="Display name for the author")
    p_add.add_argument("--feed-url", default=None, help="arXiv Atom feed URL (e.g. https://arxiv.org/a/example.atom2)")
    p_add.add_argument("--author-id", default=None, help="arXiv author identifier")
    p_add.add_argument("--orcid", default=None, help="ORCID identifier")
    p_add.add_argument("--query", default=None, help='arXiv API search query (e.g. au:"First Last")')
    p_add.add_argument("--disabled", action="store_true", help="Add author in disabled state")

    sub.add_parser("list-authors", help="List all monitored authors")

    p_preview = sub.add_parser("preview", help="Preview new papers without sending notifications")

    p_check = sub.add_parser("check-once", help="Run one check cycle and notify")
    p_check.add_argument("--dry-run", action="store_true", help="Preview without sending to Discord")

    sub.add_parser("run", help="Run the monitor in a continuous loop")

    sub.add_parser("test-embed", help="Print a sample embed payload for inspection")

    args = parser.parse_args()

    commands = {
        "init-db": cmd_init_db,
        "add-author": cmd_add_author,
        "list-authors": cmd_list_authors,
        "preview": cmd_preview,
        "check-once": cmd_check_once,
        "run": cmd_run,
        "test-embed": cmd_test_embed,
    }

    cmd = commands.get(args.command)
    if cmd:
        cmd(args)


if __name__ == "__main__":
    main()
