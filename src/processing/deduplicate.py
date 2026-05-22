"""Deduplication helpers for removing repeated or near-identical news items."""

from __future__ import annotations

import logging
import re
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

from src.models import Article

logger = logging.getLogger("finance_news_pipeline")


def deduplicate_articles(articles: Iterable[Article]) -> list[Article]:
    """Deduplicate articles by URL first, then by normalized title."""
    article_list = list(articles)
    unique_by_url: list[Article] = []
    seen_urls: set[str] = set()

    for article in article_list:
        url_key = _normalize_url_for_dedupe(article.url)
        if url_key and url_key in seen_urls:
            continue
        if url_key:
            seen_urls.add(url_key)
        unique_by_url.append(article)

    unique_articles: list[Article] = []
    seen_titles: set[str] = set()

    for article in unique_by_url:
        title_key = normalize_title_for_dedupe(article.title)
        if title_key and title_key in seen_titles:
            continue
        if title_key:
            seen_titles.add(title_key)
        unique_articles.append(article)

    removed_count = len(article_list) - len(unique_articles)
    logger.info("Removed %s duplicate articles", removed_count)
    return unique_articles


def normalize_title_for_dedupe(title: str | None) -> str:
    """Normalize titles for duplicate detection."""
    if not title:
        return ""
    normalized = re.sub(r"\s+", " ", title).strip().casefold()
    normalized = re.sub(r"[^\w\s]", "", normalized)
    return re.sub(r"\s+", " ", normalized).strip()


def _normalize_url_for_dedupe(url: str | None) -> str:
    """Normalize URLs for duplicate detection while leaving original articles unchanged."""
    if not url:
        return ""
    parts = urlsplit(url.strip())
    normalized_path = parts.path.rstrip("/")
    return urlunsplit(
        (
            parts.scheme.lower(),
            parts.netloc.lower(),
            normalized_path,
            "",
            "",
        )
    )
