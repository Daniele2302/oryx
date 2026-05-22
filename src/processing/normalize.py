"""Normalization helpers for converting source-specific records into shared article models."""

from __future__ import annotations

from dataclasses import replace
from typing import Iterable

from src.models import Article
from src.processing.clean_text import clean_article_text, normalize_whitespace
from src.utils.hashing import sha256_text


def normalize_articles(articles: Iterable[Article]) -> list[Article]:
    """Return articles with consistent cleaned fields and stable IDs."""
    normalized_articles: list[Article] = []

    for article in articles:
        cleaned = clean_article_text(article)
        normalized = replace(
            cleaned,
            id=normalize_whitespace(cleaned.id),
            source=normalize_whitespace(cleaned.source),
            source_type=normalize_whitespace(cleaned.source_type),
            title=normalize_whitespace(cleaned.title),
            language=_normalize_optional_string(cleaned.language),
            published_at=_normalize_optional_string(cleaned.published_at),
            tickers=_normalize_list(cleaned.tickers, uppercase=True),
            companies=_normalize_list(cleaned.companies),
            topics=_normalize_list(cleaned.topics),
            risk_flags=_normalize_list(cleaned.risk_flags),
            sentiment=_normalize_optional_string(cleaned.sentiment),
            alpha_score=_normalize_optional_float(cleaned.alpha_score),
            processed_at=_normalize_optional_string(cleaned.processed_at),
        )

        if not normalized.id and normalized.title and normalized.url:
            normalized = replace(
                normalized,
                id=sha256_text(normalized.stable_identity_text()),
            )

        normalized_articles.append(normalized)

    return normalized_articles


def _normalize_optional_string(value: str | None) -> str | None:
    """Normalize an optional string to a compact value or None."""
    normalized = normalize_whitespace(value)
    return normalized or None


def _normalize_list(values: list[str] | None, uppercase: bool = False) -> list[str]:
    """Normalize list values while preserving order and removing duplicates."""
    if not values:
        return []

    seen: set[str] = set()
    normalized_values: list[str] = []
    for value in values:
        normalized = normalize_whitespace(value)
        if uppercase:
            normalized = normalized.upper()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            normalized_values.append(normalized)

    return normalized_values


def _normalize_optional_float(value: float | int | str | None) -> float | None:
    """Normalize optional numeric values to float or None."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None
