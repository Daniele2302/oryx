"""Text cleaning helpers for article titles, descriptions, snippets, and source metadata."""

from __future__ import annotations

import re
from dataclasses import replace

from bs4 import BeautifulSoup

from src.models import Article

DEFAULT_MAX_TEXT_LENGTH = 5000


def clean_text(value: str | None, max_length: int = DEFAULT_MAX_TEXT_LENGTH) -> str | None:
    """Remove HTML, normalize whitespace, and safely truncate text."""
    if value is None:
        return None

    text = BeautifulSoup(str(value), "html.parser").get_text(" ", strip=True)
    text = normalize_whitespace(text)
    if not text:
        return None

    return truncate_text(text, max_length=max_length)


def normalize_whitespace(value: str | None) -> str:
    """Collapse repeated whitespace into single spaces."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def truncate_text(value: str, max_length: int = DEFAULT_MAX_TEXT_LENGTH) -> str:
    """Truncate text at a word boundary when possible."""
    if max_length <= 0 or len(value) <= max_length:
        return value

    truncated = value[:max_length].rsplit(" ", 1)[0].strip()
    return truncated or value[:max_length].strip()


def clean_article_text(article: Article, max_length: int = DEFAULT_MAX_TEXT_LENGTH) -> Article:
    """Return a copy of an article with cleaned text fields, preserving the URL exactly."""
    return replace(
        article,
        title=clean_text(article.title, max_length=500) or "",
        description=clean_text(article.description, max_length=max_length),
        content=clean_text(article.content, max_length=max_length),
        summary=clean_text(article.summary, max_length=1000),
        author=clean_text(article.author, max_length=250),
        section=clean_text(article.section, max_length=250),
    )
