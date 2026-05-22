"""Shared data models for raw articles, normalized articles, enrichments, and exports."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

from src.utils.hashing import sha256_text


def utc_now_iso() -> str:
    """Return the current UTC timestamp in ISO 8601 format."""
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Article:
    """Standard article schema used across ingestion, processing, scoring, and export."""

    id: str
    source: str
    source_type: str
    title: str
    url: str
    published_at: Optional[str] = None
    author: Optional[str] = None
    language: Optional[str] = None
    description: Optional[str] = None
    content: Optional[str] = None
    tickers: list[str] = field(default_factory=list)
    companies: list[str] = field(default_factory=list)
    topics: list[str] = field(default_factory=list)
    section: Optional[str] = None
    summary: Optional[str] = None
    sentiment: Optional[str] = None
    risk_flags: list[str] = field(default_factory=list)
    alpha_score: Optional[float] = None
    created_at: str = field(default_factory=utc_now_iso)
    processed_at: Optional[str] = None

    def to_dict(self) -> dict[str, Any]:
        """Return a plain dictionary representation suitable for JSON and CSV export."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Article":
        """Create an article from a dictionary, defaulting missing list fields to empty lists."""
        normalized = dict(data)
        for field_name in ("tickers", "companies", "topics", "risk_flags"):
            value = normalized.get(field_name)
            normalized[field_name] = list(value) if value else []
        return cls(**normalized)

    def minimal_text_for_ai(self) -> str:
        """Return compact article context for OpenAI enrichment."""
        parts = [
            ("Title", self.title),
            ("Description", self.description),
            ("Source", self.source),
            ("Published", self.published_at),
            ("Tickers", ", ".join(self.tickers) if self.tickers else None),
            ("Topics", ", ".join(self.topics) if self.topics else None),
        ]

        text_lines = [f"{label}: {value}" for label, value in parts if value]

        if self.content:
            compact_content = " ".join(self.content.split())
            if len(compact_content) <= 1200:
                text_lines.append(f"Content: {compact_content}")

        return "\n".join(text_lines)

    def stable_identity_text(self) -> str:
        """Return stable article identity text for hashing and deduplication."""
        return "\n".join(
            value.strip()
            for value in (self.title, self.url, self.published_at or "")
            if value and value.strip()
        )


def create_example_article() -> Article:
    """Create a small example article for smoke testing the schema."""
    article = Article(
        id="",
        source="Example Finance RSS",
        source_type="rss",
        title="Example company reports stronger quarterly revenue",
        url="https://example.com/finance/example-company-quarterly-revenue",
        published_at="2026-05-22T12:00:00+00:00",
        author="Example Desk",
        language="en",
        description="A short placeholder article used to test the Article schema.",
        tickers=["EXM"],
        companies=["Example Company"],
        topics=["earnings", "revenue"],
        section="markets",
    )
    article.id = sha256_text(article.stable_identity_text())
    return article


def self_test() -> None:
    """Create one article and print its dictionary representation."""
    print(create_example_article().to_dict())


if __name__ == "__main__":
    self_test()
