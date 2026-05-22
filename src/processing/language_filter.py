"""Language filtering helpers for keeping articles in supported languages."""

from __future__ import annotations

import logging
from dataclasses import replace
from typing import Iterable

from langdetect import DetectorFactory, LangDetectException, detect

from src.models import Article
from src.processing.clean_text import normalize_whitespace

DetectorFactory.seed = 0

logger = logging.getLogger("finance_news_pipeline")

ENGLISH_ORIENTED_SOURCES = {
    "bbc",
    "bloomberg",
    "cnbc",
    "financial times",
    "forbes",
    "gdelt",
    "marketwatch",
    "reuters",
    "sec edgar",
    "the wall street journal",
    "yahoo finance",
}


def filter_english_articles(articles: Iterable[Article]) -> list[Article]:
    """Return articles detected as English from title and description text."""
    article_list = list(articles)
    kept_articles: list[Article] = []

    for article in article_list:
        text = normalize_whitespace(f"{article.title or ''} {article.description or ''}")
        if not text:
            if _source_is_english_oriented(article.source):
                kept_articles.append(replace(article, language=article.language or "en"))
            continue

        try:
            detected_language = detect(text)
        except LangDetectException:
            if _source_is_english_oriented(article.source):
                kept_articles.append(replace(article, language=article.language or "en"))
            continue

        if detected_language == "en":
            kept_articles.append(replace(article, language="en"))

    logger.info("Kept %s English articles out of %s", len(kept_articles), len(article_list))
    return kept_articles


def _source_is_english_oriented(source: str | None) -> bool:
    """Return whether a source name is known to be English-oriented."""
    normalized_source = normalize_whitespace(source).casefold()
    return any(source_name in normalized_source for source_name in ENGLISH_ORIENTED_SOURCES)
