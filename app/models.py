from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Author:
    id: Optional[int] = None
    display_name: str = ""
    author_identifier: Optional[str] = None
    orcid: Optional[str] = None
    author_query: Optional[str] = None
    feed_url: Optional[str] = None
    enabled: bool = True
    last_checked_at: Optional[str] = None
    last_success_at: Optional[str] = None
    last_error: Optional[str] = None
    created_at: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "display_name": self.display_name,
            "author_identifier": self.author_identifier,
            "orcid": self.orcid,
            "author_query": self.author_query,
            "feed_url": self.feed_url,
            "enabled": self.enabled,
            "last_checked_at": self.last_checked_at,
            "last_success_at": self.last_success_at,
            "last_error": self.last_error,
            "created_at": self.created_at,
        }

    @classmethod
    def from_row(cls, row: tuple) -> "Author":
        return cls(
            id=row[0],
            display_name=row[1],
            author_identifier=row[2],
            orcid=row[3],
            author_query=row[4],
            feed_url=row[5],
            enabled=bool(row[6]),
            last_checked_at=row[7],
            last_success_at=row[8],
            last_error=row[9],
            created_at=row[10],
        )


@dataclass
class Paper:
    arxiv_id: str = ""
    version: Optional[str] = None
    title: str = ""
    authors: str = ""
    summary: Optional[str] = None
    primary_category: Optional[str] = None
    categories: Optional[str] = None
    published_at: Optional[str] = None
    updated_at: Optional[str] = None
    abstract_url: str = ""
    pdf_url: Optional[str] = None
    first_seen_at: Optional[str] = None
    notified_at: Optional[str] = None

    @property
    def base_id(self) -> str:
        """Return the canonical base arXiv ID without version suffix (e.g. 2505.12345)."""
        return self.arxiv_id.rsplit("v", 1)[0] if self.arxiv_id else ""

    @property
    def version_number(self) -> int:
        """Return the version number from the arxiv_id (e.g. 1 from 2505.12345v1)."""
        if not self.arxiv_id or "v" not in self.arxiv_id:
            return 0
        try:
            return int(self.arxiv_id.rsplit("v", 1)[1])
        except (ValueError, IndexError):
            return 0

    def to_dict(self) -> dict:
        return {
            "arxiv_id": self.arxiv_id,
            "version": self.version,
            "title": self.title,
            "authors": self.authors,
            "summary": self.summary,
            "primary_category": self.primary_category,
            "categories": self.categories,
            "published_at": self.published_at,
            "updated_at": self.updated_at,
            "abstract_url": self.abstract_url,
            "pdf_url": self.pdf_url,
            "first_seen_at": self.first_seen_at,
            "notified_at": self.notified_at,
        }

    @classmethod
    def from_row(cls, row: tuple) -> "Paper":
        return cls(
            arxiv_id=row[0],
            version=row[1],
            title=row[2],
            authors=row[3],
            summary=row[4],
            primary_category=row[5],
            categories=row[6],
            published_at=row[7],
            updated_at=row[8],
            abstract_url=row[9],
            pdf_url=row[10],
            first_seen_at=row[11],
            notified_at=row[12],
        )
