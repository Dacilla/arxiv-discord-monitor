import logging
from datetime import datetime, timezone
from typing import Optional

from app.config import (
    DISCORD_WEBHOOK_URL,
    FILTER_MATH_ONLY,
    NOTIFY_ON_NEW_VERSIONS,
    resolve_db_path,
)
from app.db import (
    get_enabled_authors,
    resolve_paper_for_notification,
    insert_paper,
    mark_notified,
    update_paper_version,
    update_author_checked,
    paper_exists,
)
from app.arxiv_client import fetch_papers_for_author, filter_math_papers
from app.discord_webhook import send_webhook
from app.models import Paper

logger = logging.getLogger(__name__)


def process_author(
    author,
    db_path: str,
    dry_run: bool = False,
) -> list[Paper]:
    """
    Fetch papers for one author, filter, deduplicate, and notify.

    Returns list of newly notified papers.
    """
    notified: list[Paper] = []

    try:
        papers = fetch_papers_for_author(
            feed_url=author.feed_url or None,
            author_query=author.author_query or None,
        )
    except Exception as e:
        logger.error("Error fetching papers for %s: %s", author.display_name, e)
        update_author_checked(author.id, success=False, error_msg=str(e), db_path=db_path)
        return notified

    if FILTER_MATH_ONLY and papers:
        before = len(papers)
        papers = filter_math_papers(papers)
        logger.info("Math filter: %d -> %d papers", before, len(papers))

    for paper in papers:
        should_notify = resolve_paper_for_notification(
            paper,
            notify_on_new_versions=NOTIFY_ON_NEW_VERSIONS,
            db_path=db_path,
        )

        if should_notify is None:
            if paper_exists(paper.base_id, db_path):
                if paper.version_number > 0 and NOTIFY_ON_NEW_VERSIONS is False:
                    logger.debug("Skipping version update for %s", paper.arxiv_id)
                else:
                    logger.debug("Skipping duplicate %s", paper.arxiv_id)
            continue

        insert_paper(paper, db_path=db_path)

        if DISCORD_WEBHOOK_URL:
            success = send_webhook(DISCORD_WEBHOOK_URL, paper, dry_run=dry_run)
            if success and not dry_run:
                mark_notified(paper.arxiv_id, db_path=db_path)
                notified.append(paper)
                logger.info("Notified: %s - %s", paper.base_id, paper.title)
        else:
            logger.warning("No DISCORD_WEBHOOK_URL configured; paper not sent")
            insert_paper(paper, db_path=db_path)

    try:
        update_author_checked(author.id, success=True, db_path=db_path)
    except Exception:
        pass

    return notified


def check_once(db_path: Optional[str] = None, dry_run: bool = False) -> dict[str, list[Paper]]:
    """Run a single check cycle for all enabled authors."""
    path = db_path or resolve_db_path()
    authors = get_enabled_authors(path)

    if not authors:
        logger.warning("No enabled authors found in database")
        return {}

    results: dict[str, list[Paper]] = {}
    for author in authors:
        logger.info("Checking author: %s", author.display_name)
        papers = process_author(author, db_path=path, dry_run=dry_run)
        results[author.display_name] = papers

    total = sum(len(v) for v in results.values())
    logger.info("Check complete. %d new papers notified across %d authors.", total, len(authors))
    return results


def preview(db_path: Optional[str] = None) -> dict[str, list[Paper]]:
    """Preview papers without sending notifications or storing them."""
    path = db_path or resolve_db_path()
    authors = get_enabled_authors(path)

    if not authors:
        logger.warning("No enabled authors found")
        return {}

    results: dict[str, list[Paper]] = {}
    for author in authors:
        try:
            papers = fetch_papers_for_author(
                feed_url=author.feed_url or None,
                author_query=author.author_query or None,
            )
        except Exception as e:
            logger.error("Error fetching papers for %s: %s", author.display_name, e)
            results[author.display_name] = []
            continue

        if FILTER_MATH_ONLY:
            papers = filter_math_papers(papers)

        new_papers = []
        for paper in papers:
            if not paper_exists(paper.base_id, path):
                new_papers.append(paper)

        results[author.display_name] = new_papers
        logger.info(
            "%s: %d total, %d new (not yet seen)",
            author.display_name,
            len(papers),
            len(new_papers),
        )

    return results
