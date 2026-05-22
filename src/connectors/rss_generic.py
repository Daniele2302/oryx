"""Generic RSS connector for public and official RSS feeds."""

from __future__ import annotations

import argparse
import json
import logging
from typing import Any

import feedparser
import requests
from bs4 import BeautifulSoup

from src.connectors.base import BaseConnector
from src.models import Article
from src.utils.hashing import sha256_text

logger = logging.getLogger("finance_news_pipeline")


class GenericRSSConnector(BaseConnector):
    """Connector for public RSS and Atom feeds."""

    def __init__(self, source_name: str, feed_url: str, max_articles: int | None = None) -> None:
        super().__init__(source_name=source_name, source_type="rss")
        self.feed_url = feed_url
        self.max_articles = max_articles

    def fetch(self) -> list[Article]:
        """Fetch RSS entries and convert valid items to Article objects."""
        try:
            response = requests.get(
                self.feed_url,
                headers={"User-Agent": "finance-news-pipeline/0.1"},
                timeout=15,
            )
            response.raise_for_status()
            parsed_feed = feedparser.parse(response.content)
        except requests.RequestException as exc:
            logger.warning("RSS feed fetch failed for %s: %s", self.feed_url, exc)
            return []
        except Exception as exc:
            logger.warning("RSS feed parsing failed for %s: %s", self.feed_url, exc)
            return []

        entries = parsed_feed.get("entries", [])
        if parsed_feed.get("bozo") and not entries:
            logger.warning(
                "RSS feed parsing failed for %s: %s",
                self.feed_url,
                parsed_feed.get("bozo_exception"),
            )
            return []

        articles: list[Article] = []
        for entry in entries:
            article = self.normalize_item(entry)
            if article is None:
                continue
            articles.append(article)

        if self.max_articles is not None:
            articles = articles[: self.max_articles]

        logger.info("Fetched %s articles from %s", len(articles), self.source_name)
        return articles

    def normalize_item(self, item: Any) -> Article | None:
        """Convert one RSS entry into the standard Article schema."""
        title = _clean_text(_entry_value(item, "title"))
        url = _entry_value(item, "link")

        if not title or not url:
            logger.debug("Skipping RSS item without title or URL from %s", self.source_name)
            return None

        description = _first_present(
            _entry_value(item, "summary"),
            _entry_value(item, "description"),
            _entry_value(item, "subtitle"),
        )
        description = _clean_text(description)

        published_at = _first_present(
            _entry_value(item, "published"),
            _entry_value(item, "updated"),
            _entry_value(item, "created"),
        )

        author = _clean_text(_entry_value(item, "author"))
        section = _extract_section(item)

        article = Article(
            id="",
            source=self.source_name,
            source_type=self.source_type,
            title=title,
            url=url,
            published_at=published_at,
            author=author,
            description=description,
            section=section,
        )
        article.id = sha256_text(article.stable_identity_text())
        return article


def _entry_value(item: Any, key: str) -> str | None:
    """Read a value from a feedparser entry object."""
    value = item.get(key) if hasattr(item, "get") else getattr(item, key, None)
    if value is None:
        return None
    return str(value).strip()


def _first_present(*values: str | None) -> str | None:
    """Return the first non-empty string."""
    for value in values:
        if value and value.strip():
            return value.strip()
    return None


def _clean_text(value: str | None) -> str | None:
    """Convert optional RSS HTML snippets into compact plain text."""
    if not value:
        return None
    text = BeautifulSoup(value, "html.parser").get_text(" ", strip=True)
    return " ".join(text.split()) or None


def _extract_section(item: Any) -> str | None:
    """Extract the first RSS tag/category as a section when available."""
    tags = item.get("tags", []) if hasattr(item, "get") else []
    if not tags:
        return None

    first_tag = tags[0]
    term = first_tag.get("term") if hasattr(first_tag, "get") else getattr(first_tag, "term", None)
    return _clean_text(str(term)) if term else None


def fetch_and_print(feed_url: str, source_name: str = "Public RSS", limit: int = 3) -> None:
    """Fetch a public RSS feed and print the first normalized articles as dictionaries."""
    connector = GenericRSSConnector(source_name=source_name, feed_url=feed_url)
    articles = connector.fetch()[:limit]
    print(json.dumps([article.to_dict() for article in articles], indent=2, ensure_ascii=False))


def main() -> None:
    """Run a small RSS connector smoke test from the command line."""
    parser = argparse.ArgumentParser(description="Fetch and normalize a public RSS feed.")
    parser.add_argument("feed_url", help="Safe public RSS or Atom feed URL to fetch.")
    parser.add_argument("--source-name", default="Public RSS", help="Human-readable source name.")
    parser.add_argument("--limit", type=int, default=3, help="Number of normalized articles to print.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
    fetch_and_print(args.feed_url, source_name=args.source_name, limit=args.limit)


if __name__ == "__main__":
    main()
