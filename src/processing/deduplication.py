"""Deduplication utilities for normalized article dictionaries."""

from __future__ import annotations

import logging
import re
import string
from typing import Any

from rapidfuzz import fuzz

from src.processing.normalization import normalize_url


logger = logging.getLogger("finance_news_pipeline")


def normalize_for_dedup(text: str | None) -> str:
    """Normalize text for exact title and near-title deduplication."""
    if text is None:
        return ""
    value = str(text).lower().strip()
    value = value.translate(str.maketrans("", "", string.punctuation))
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def article_quality_score(article: dict[str, Any]) -> float:
    """Score article quality so richer records are retained first."""
    if not isinstance(article, dict):
        return 0.0

    score = 0.0
    if article.get("url"):
        score += 3.0
    if article.get("title"):
        score += 2.0
    if article.get("source"):
        score += 1.0
    if article.get("published_at"):
        score += 1.0
    score += min(len(str(article.get("clean_text") or "")) / 500.0, 3.0)
    return score


def deduplicate_by_url(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove exact duplicate non-empty URLs, keeping first occurrence."""
    seen_urls: set[str] = set()
    unique: list[dict[str, Any]] = []

    for article in articles or []:
        if not isinstance(article, dict):
            continue
        url = normalize_url(article.get("url")).lower()
        if url and url in seen_urls:
            continue
        if url:
            seen_urls.add(url)
        unique.append(article)

    return unique


def deduplicate_by_title(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Remove exact duplicate normalized titles, keeping first occurrence."""
    seen_titles: set[str] = set()
    unique: list[dict[str, Any]] = []

    for article in articles or []:
        if not isinstance(article, dict):
            continue
        title = normalize_for_dedup(article.get("title"))
        if title and title in seen_titles:
            continue
        if title:
            seen_titles.add(title)
        unique.append(article)

    return unique


def deduplicate_near_titles(
    articles: list[dict[str, Any]],
    threshold: int = 90,
) -> list[dict[str, Any]]:
    """Remove near-duplicate titles using rapidfuzz similarity."""
    unique: list[dict[str, Any]] = []
    kept_titles: list[str] = []

    for article in articles or []:
        if not isinstance(article, dict):
            continue
        title = normalize_for_dedup(article.get("title"))
        if not title:
            unique.append(article)
            continue

        is_duplicate = False
        for kept_title in kept_titles:
            if abs(len(title) - len(kept_title)) > max(len(title), len(kept_title)) * 0.4:
                continue
            if fuzz.token_sort_ratio(title, kept_title) >= threshold:
                is_duplicate = True
                break

        if not is_duplicate:
            kept_titles.append(title)
            unique.append(article)

    return unique


def deduplicate_articles(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Run URL, exact-title, and near-title deduplication in sequence."""
    sorted_articles = sorted(articles or [], key=article_quality_score, reverse=True)
    logger.info("Deduplication starting articles: %s", len(sorted_articles))

    by_url = deduplicate_by_url(sorted_articles)
    logger.info("After URL deduplication: %s", len(by_url))

    by_title = deduplicate_by_title(by_url)
    logger.info("After exact-title deduplication: %s", len(by_title))

    near_title = deduplicate_near_titles(by_title)
    logger.info("After near-title deduplication: %s", len(near_title))

    return near_title
