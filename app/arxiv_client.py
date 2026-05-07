import logging
import re
import time
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import urlencode

import feedparser
import requests

from app.models import Paper

logger = logging.getLogger(__name__)

ARXIV_API_BASE = "https://export.arxiv.org/api/query"
REQUEST_TIMEOUT = 30

_ID_PATTERN = re.compile(
    r"(?:arxiv\.org/abs/)?(\d{4}\.\d{4,5})(v\d+)?",
    re.IGNORECASE,
)

_MATH_CATEGORY = re.compile(r"^math[.\-]", re.IGNORECASE)


def _extract_arxiv_id(raw_id: str) -> tuple[str, str, Optional[str]]:
    """
    Parse a raw arXiv identifier into (base_id, arxiv_id, version).

    Returns (base_id, arxiv_id, version_number).

    Examples:
        "http://arxiv.org/abs/2505.12345v1" -> ("2505.12345", "2505.12345v1", 1)
        "2505.12345" -> ("2505.12345", "2505.12345", None)
    """
    match = _ID_PATTERN.search(raw_id)
    if not match:
        return raw_id, raw_id, None

    base = match.group(1)
    ver_str = (match.group(2) or "").lstrip("v")
    version = int(ver_str) if ver_str else None
    arxiv_id = f"{base}v{version}" if version else base
    return base, arxiv_id, version


def _safe_strip(text: Optional[str]) -> str:
    if not text:
        return ""
    return " ".join(text.replace("\n", " ").split())


def _is_math_category(cat: str) -> bool:
    return bool(_MATH_CATEGORY.match(cat))


def filter_math_papers(papers: list[Paper]) -> list[Paper]:
    return [
        p for p in papers
        if (p.primary_category and _is_math_category(p.primary_category))
        or (p.categories and any(_is_math_category(c.strip()) for c in p.categories.split()))
    ]


def _parse_categories(entry) -> tuple[Optional[str], Optional[str]]:
    primary = None
    all_cats = []

    if hasattr(entry, "tags"):
        for tag in entry.tags:
            if tag.get("scheme") == "http://arxiv.org/schemas/atom":
                cat = tag.get("term", "")
                if cat:
                    all_cats.append(cat)
            elif tag.get("term") and _is_math_category(tag.get("term", "")):
                all_cats.append(tag["term"])

    arxiv_primary = entry.get("arxiv_primary_category", {})
    if arxiv_primary:
        primary = arxiv_primary.get("term", "")

    if not all_cats:
        return primary, None

    cats_str = ", ".join(all_cats)
    return primary or all_cats[0], cats_str


def _entry_to_paper(entry) -> Paper:
    raw_id = entry.get("id", "")
    base_id, arxiv_id, version = _extract_arxiv_id(raw_id)

    primary, categories_str = _parse_categories(entry)

    title = _safe_strip(entry.get("title", ""))

    authors_list = []
    for author in entry.get("authors", []):
        name = author.get("name", "")
        if name:
            authors_list.append(name)
    authors = ", ".join(authors_list)

    summary = _safe_strip(entry.get("summary", ""))

    published = entry.get("published", "")
    if published:
        try:
            dt = datetime.strptime(published, "%Y-%m-%dT%H:%M:%SZ")
            published = dt.strftime("%Y-%m-%d")
        except ValueError:
            pass

    updated = entry.get("updated", "")
    if updated:
        try:
            dt = datetime.strptime(updated, "%Y-%m-%dT%H:%M:%SZ")
            updated = dt.isoformat()
        except ValueError:
            pass

    abstract_url = entry.get("link", "")
    if not abstract_url.startswith("http"):
        abstract_url = f"https://arxiv.org/abs/{base_id}"

    pdf_url = f"https://arxiv.org/pdf/{base_id}"

    now = datetime.now(timezone.utc).isoformat()

    return Paper(
        arxiv_id=arxiv_id,
        version=str(version) if version else None,
        title=title,
        authors=authors,
        summary=summary,
        primary_category=primary,
        categories=categories_str,
        published_at=published,
        updated_at=updated,
        abstract_url=abstract_url,
        pdf_url=pdf_url,
        first_seen_at=now,
        notified_at=None,
    )


def fetch_atom_feed(feed_url: str) -> list[Paper]:
    """
    Fetch and parse an arXiv Atom feed.

    Works with:
      https://arxiv.org/a/<identifier>.atom2
      https://arxiv.org/a/<orcid>.atom2
    """
    logger.info("Fetching Atom feed: %s", feed_url)

    feed = feedparser.parse(feed_url)

    if feed.bozo and not feed.entries:
        logger.error("Feed parse error for %s: %s", feed_url, feed.bozo_exception)
        return []

    papers = []
    for entry in feed.entries:
        paper = _entry_to_paper(entry)
        papers.append(paper)

    logger.info("Atom feed returned %d entries", len(papers))
    return papers


def fetch_api_search(
    author_query: str,
    max_results: int = 10,
) -> list[Paper]:
    """
    Search arXiv API by author name.

    Uses: http://export.arxiv.org/api/query?search_query=au:"Name"&sortBy=submittedDate&max_results=10
    """
    params = {
        "search_query": author_query,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
        "max_results": max_results,
    }
    url = f"{ARXIV_API_BASE}?{urlencode(params)}"
    logger.info("Querying arXiv API: %s", url)

    for attempt in range(3):
        try:
            resp = requests.get(url, timeout=REQUEST_TIMEOUT)
            resp.raise_for_status()
            break
        except requests.RequestException as e:
            if attempt < 2:
                wait = 2 ** attempt
                logger.warning("arXiv API request failed (attempt %d): %s. Retrying in %ds...", attempt + 1, e, wait)
                time.sleep(wait)
            else:
                logger.error("arXiv API request failed after 3 attempts: %s", e)
                return []

    feed = feedparser.parse(resp.text)

    if feed.bozo and not feed.entries:
        logger.error("arXiv API response parse error: %s", feed.bozo_exception)
        return []

    papers = []
    for entry in feed.entries:
        paper = _entry_to_paper(entry)
        papers.append(paper)

    logger.info("arXiv API search returned %d entries", len(papers))
    return papers


def fetch_papers_for_author(
    feed_url: Optional[str] = None,
    author_query: Optional[str] = None,
) -> list[Paper]:
    """Fetch papers for an author using preferred method (feed first, then API)."""
    papers: list[Paper] = []

    if feed_url:
        papers.extend(fetch_atom_feed(feed_url))

    if author_query and not feed_url:
        papers.extend(fetch_api_search(author_query))

    return papers
