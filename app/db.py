import sqlite3
import logging
from datetime import datetime, timezone
from typing import Optional

from app.config import resolve_db_path
from app.models import Author, Paper

logger = logging.getLogger(__name__)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS monitored_authors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    display_name TEXT NOT NULL,
    author_identifier TEXT,
    orcid TEXT,
    author_query TEXT,
    feed_url TEXT,
    enabled INTEGER NOT NULL DEFAULT 1,
    last_checked_at TEXT,
    last_success_at TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS papers (
    arxiv_id TEXT PRIMARY KEY,
    version TEXT,
    title TEXT NOT NULL,
    authors TEXT NOT NULL,
    summary TEXT,
    primary_category TEXT,
    categories TEXT,
    published_at TEXT,
    updated_at TEXT,
    abstract_url TEXT NOT NULL,
    pdf_url TEXT,
    first_seen_at TEXT NOT NULL,
    notified_at TEXT
);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    path = db_path or resolve_db_path()
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db(db_path: Optional[str] = None) -> None:
    path = db_path or resolve_db_path()
    logger.info("Initialising database at %s", path)
    conn = get_connection(path)
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


def add_author(author: Author, db_path: Optional[str] = None) -> int:
    conn = get_connection(db_path)
    try:
        now = _now()
        cursor = conn.execute(
            """INSERT INTO monitored_authors
               (display_name, author_identifier, orcid, author_query, feed_url, enabled, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (
                author.display_name,
                author.author_identifier,
                author.orcid,
                author.author_query,
                author.feed_url,
                int(author.enabled),
                now,
            ),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def list_authors(db_path: Optional[str] = None) -> list[Author]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM monitored_authors ORDER BY id"
        ).fetchall()
        return [Author.from_row(tuple(r)) for r in rows]
    finally:
        conn.close()


def get_author(author_id: int, db_path: Optional[str] = None) -> Optional[Author]:
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT * FROM monitored_authors WHERE id = ?", (author_id,)
        ).fetchone()
        if row is None:
            return None
        return Author.from_row(tuple(row))
    finally:
        conn.close()


def get_enabled_authors(db_path: Optional[str] = None) -> list[Author]:
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT * FROM monitored_authors WHERE enabled = 1 ORDER BY id"
        ).fetchall()
        return [Author.from_row(tuple(r)) for r in rows]
    finally:
        conn.close()


def update_author_checked(
    author_id: int,
    success: bool,
    error_msg: Optional[str] = None,
    db_path: Optional[str] = None,
) -> None:
    conn = get_connection(db_path)
    try:
        now = _now()
        if success:
            conn.execute(
                """UPDATE monitored_authors
                   SET last_checked_at = ?, last_success_at = ?, last_error = NULL
                   WHERE id = ?""",
                (now, now, author_id),
            )
        else:
            conn.execute(
                """UPDATE monitored_authors
                   SET last_checked_at = ?, last_error = ?
                   WHERE id = ?""",
                (now, error_msg, author_id),
            )
        conn.commit()
    finally:
        conn.close()


def paper_exists(base_id: str, db_path: Optional[str] = None) -> bool:
    """Check if any version of a paper with the given base_id exists."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT 1 FROM papers WHERE arxiv_id LIKE ? LIMIT 1",
            (f"{base_id}%",),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def insert_paper(paper: Paper, db_path: Optional[str] = None) -> None:
    conn = get_connection(db_path)
    try:
        conn.execute(
            """INSERT OR IGNORE INTO papers
               (arxiv_id, version, title, authors, summary, primary_category,
                categories, published_at, updated_at, abstract_url, pdf_url,
                first_seen_at, notified_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                paper.arxiv_id,
                paper.version,
                paper.title,
                paper.authors,
                paper.summary,
                paper.primary_category,
                paper.categories,
                paper.published_at,
                paper.updated_at,
                paper.abstract_url,
                paper.pdf_url,
                paper.first_seen_at or _now(),
                paper.notified_at,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def mark_notified(arxiv_id: str, db_path: Optional[str] = None) -> None:
    conn = get_connection(db_path)
    try:
        now = _now()
        conn.execute(
            "UPDATE papers SET notified_at = ? WHERE arxiv_id = ?",
            (now, arxiv_id),
        )
        conn.commit()
    finally:
        conn.close()


def is_base_id_notified(base_id: str, db_path: Optional[str] = None) -> bool:
    """Check if any version of a base_id has been notified."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT 1 FROM papers WHERE arxiv_id LIKE ? AND notified_at IS NOT NULL LIMIT 1",
            (f"{base_id}%",),
        ).fetchone()
        return row is not None
    finally:
        conn.close()


def get_stored_version(base_id: str, db_path: Optional[str] = None) -> Optional[int]:
    """Get the highest stored version number for a paper base_id; None if not stored."""
    conn = get_connection(db_path)
    try:
        row = conn.execute(
            "SELECT MAX(CAST(COALESCE(version, '1') AS INTEGER)) FROM papers WHERE arxiv_id LIKE ?",
            (f"{base_id}%",),
        ).fetchone()
        if row is None or row[0] is None:
            return None
        try:
            return int(row[0])
        except (ValueError, TypeError):
            return 1
    finally:
        conn.close()


def update_paper_version(paper: Paper, db_path: Optional[str] = None) -> None:
    """Update a paper record with a new version (arxiv_id changes)."""
    conn = get_connection(db_path)
    try:
        conn.execute(
            """UPDATE papers SET arxiv_id = ?, version = ?, title = ?, summary = ?,
               updated_at = ?
               WHERE arxiv_id LIKE ?""",
            (
                paper.arxiv_id,
                paper.version,
                paper.title,
                paper.summary,
                paper.updated_at or _now(),
                f"{paper.base_id}%",
            ),
        )
        conn.commit()
    finally:
        conn.close()


def resolve_paper_for_notification(
    paper: Paper,
    notify_on_new_versions: bool = False,
    db_path: Optional[str] = None,
) -> Optional[Paper]:
    """
    Determine if a paper should be notified.

    Returns the paper if it should be notified, None otherwise.
    - New base IDs are always returned.
    - Version updates are returned only if notify_on_new_versions is True.
    """
    if not paper_exists(paper.base_id, db_path):
        return paper

    if is_base_id_notified(paper.base_id, db_path):
        if not notify_on_new_versions:
            return None
        stored_ver = get_stored_version(paper.base_id, db_path)
        if stored_ver is not None and paper.version_number > stored_ver:
            return paper
        return None

    return paper
