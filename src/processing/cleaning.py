"""Text cleaning utilities for normalized article dictionaries."""

from __future__ import annotations

import html
import logging
import re
from typing import Any

from bs4 import BeautifulSoup


logger = logging.getLogger("finance_news_pipeline")

RSS_BOILERPLATE_PATTERNS = [
    r"\bread more\b",
    r"\bcontinue reading\b",
    r"\bclick here\b",
]


def clean_text(text: str | None) -> str:
    """Clean simple HTML/snippet text into normalized plain text."""
    if text is None:
        return ""

    value = str(text)
    if not value.strip():
        return ""

    value = html.unescape(value)
    value = BeautifulSoup(value, "html.parser").get_text(" ")

    for pattern in RSS_BOILERPLATE_PATTERNS:
        value = re.sub(pattern, " ", value, flags=re.IGNORECASE)

    value = re.sub(r"\n{3,}", "\n\n", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def _first_text(article: dict[str, Any], fields: list[str]) -> str:
    """Return the first non-empty article text field."""
    for field in fields:
        value = article.get(field)
        if value is not None and str(value).strip():
            return str(value)
    return ""


def clean_article(article: dict[str, Any]) -> dict[str, Any]:
    """Clean one article and store the result in `clean_text`."""
    if not isinstance(article, dict):
        return {}

    text = _first_text(article, ["raw_text", "description", "summary", "title"])
    cleaned = clean_text(text)
    article["clean_text"] = cleaned
    article["raw_text_length"] = len(str(article.get("raw_text") or ""))
    return article


def clean_articles(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Clean a list of articles without letting one bad record stop the run."""
    cleaned_articles: list[dict[str, Any]] = []

    for article in articles or []:
        try:
            cleaned = clean_article(article)
            if cleaned:
                cleaned_articles.append(cleaned)
        except Exception as exc:
            logger.warning("Skipping article after text cleaning error: %s", exc)

    logger.info("Cleaned %s articles.", len(cleaned_articles))
    return cleaned_articles
