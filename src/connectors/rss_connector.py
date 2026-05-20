"""Generic RSS/Atom connector for public finance news metadata."""

from __future__ import annotations

import logging
from typing import Any

import feedparser
import requests


logger = logging.getLogger("finance_news_pipeline")


def _entry_value(entry: Any, key: str) -> str:
    """Safely read a value from a feedparser entry."""
    value = entry.get(key, "")
    if value is None:
        return ""
    return str(value).strip()


def _entry_source(entry: Any, source_name: str) -> str:
    """Resolve a readable source name from feed metadata."""
    if source_name:
        return source_name

    source = entry.get("source", {})
    if isinstance(source, dict):
        title = source.get("title", "")
        if title:
            return str(title).strip()

    return ""


def fetch_rss_feed(
    feed_url: str,
    source_name: str = "",
    max_items: int = 30,
    timeout: int = 15,
) -> list[dict[str, Any]]:
    """Fetch a public RSS/Atom feed and return raw article dictionaries.

    The connector only collects feed metadata and snippets exposed by the feed.
    It does not scrape article pages or attempt full-text extraction.
    """
    if not feed_url:
        logger.warning("RSS feed URL is missing for source '%s'.", source_name or "unknown")
        return []

    try:
        response = requests.get(
            feed_url,
            headers={"User-Agent": "finance-news-pipeline/0.1"},
            timeout=timeout,
        )
        response.raise_for_status()
    except requests.Timeout:
        logger.warning("RSS feed timed out for %s.", feed_url)
        return []
    except requests.ConnectionError as exc:
        logger.warning("RSS feed connection error for %s: %s", feed_url, exc)
        return []
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        logger.warning("RSS feed returned HTTP status %s for %s.", status, feed_url)
        return []
    except requests.RequestException as exc:
        logger.warning("RSS feed fetch failed for %s: %s", feed_url, exc)
        return []

    parsed_feed = feedparser.parse(response.content)

    if getattr(parsed_feed, "bozo", False):
        error = getattr(parsed_feed, "bozo_exception", "unknown feed parse error")
        logger.warning("RSS feed may be malformed for %s: %s", feed_url, error)

    entries = getattr(parsed_feed, "entries", []) or []
    if not entries:
        logger.warning("RSS feed returned no entries for %s.", feed_url)
        return []

    articles: list[dict[str, Any]] = []
    for entry in entries[: max(0, max_items)]:
        published = (
            _entry_value(entry, "published")
            or _entry_value(entry, "updated")
            or _entry_value(entry, "created")
        )
        description = _entry_value(entry, "summary") or _entry_value(entry, "description")
        source = _entry_source(entry, source_name)

        articles.append(
            {
                "title": _entry_value(entry, "title"),
                "url": _entry_value(entry, "link"),
                "published_at": published,
                "source": source,
                "source_type": "rss",
                "description": description,
                "raw_text": description,
            }
        )

    logger.info("Collected %s RSS articles from %s.", len(articles), source_name or feed_url)
    return articles


def fetch_multiple_rss_feeds(
    feeds: list[dict[str, str]],
    max_items_per_feed: int = 30,
    timeout: int = 15,
) -> list[dict[str, Any]]:
    """Fetch several RSS feeds and continue if one feed fails."""
    articles: list[dict[str, Any]] = []

    for feed in feeds:
        feed_name = str(feed.get("name", "")).strip()
        feed_url = str(feed.get("url", "")).strip()
        source_max_items = int(feed.get("max_items") or max_items_per_feed)
        try:
            feed_articles = fetch_rss_feed(
                feed_url=feed_url,
                source_name=feed_name,
                max_items=source_max_items,
                timeout=timeout,
            )
        except Exception as exc:
            logger.warning("RSS feed failed for %s: %s", feed_name or feed_url, exc)
            feed_articles = []

        logger.info("RSS source '%s' collected %s articles.", feed_name or feed_url, len(feed_articles))
        articles.extend(feed_articles)

    return articles
