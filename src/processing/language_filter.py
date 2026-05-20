"""Language filtering utilities for normalized article dictionaries."""

from __future__ import annotations

import logging
from typing import Any

from langdetect import LangDetectException, detect


logger = logging.getLogger("finance_news_pipeline")

KNOWN_ENGLISH_SOURCES = {
    "yahoo finance",
    "federal reserve",
    "european central bank",
    "reuters",
    "cnbc",
    "marketwatch",
    "bloomberg",
}


def _safe_text(value: Any) -> str:
    """Return a stripped string for language detection inputs."""
    if value is None:
        return ""
    return str(value).strip()


def _combined_article_text(article: dict[str, Any]) -> str:
    """Build a practical text sample from article fields."""
    parts = [
        _safe_text(article.get("title")),
        _safe_text(article.get("description")),
        _safe_text(article.get("raw_text")),
        _safe_text(article.get("summary")),
    ]
    return " ".join(part for part in parts if part).strip()


def detect_article_language(article: dict[str, Any]) -> str:
    """Detect article language, returning a language code or blank if unknown."""
    language = _safe_text(article.get("language")).lower()
    if language:
        language = language.split("-")[0]
        if language in {"en", "eng", "english"}:
            return "en"
        return language

    text = _combined_article_text(article)
    if len(text) < 20:
        return ""

    try:
        return detect(text)
    except LangDetectException:
        return ""
    except Exception as exc:
        logger.warning("Language detection failed unexpectedly: %s", exc)
        return ""


def _is_known_english_source(article: dict[str, Any]) -> bool:
    """Return whether the source is likely to publish English text."""
    source = _safe_text(article.get("source")).lower()
    domain = _safe_text(article.get("source_domain")).lower()
    return any(name in source or name in domain for name in KNOWN_ENGLISH_SOURCES)


def filter_english_articles(
    articles: list[dict[str, Any]],
    default_language: str = "en",
) -> list[dict[str, Any]]:
    """Keep English-language articles and remove likely non-English records."""
    kept: list[dict[str, Any]] = []
    removed = 0

    for article in articles or []:
        if not isinstance(article, dict):
            removed += 1
            continue

        language = detect_article_language(article)
        text = _combined_article_text(article)

        if language == "en":
            article["language"] = "en"
            kept.append(article)
        elif not language and len(text) < 20 and _is_known_english_source(article):
            article["language"] = default_language
            kept.append(article)
        else:
            removed += 1

    logger.info("Language filter kept %s English articles and removed %s.", len(kept), removed)
    return kept
