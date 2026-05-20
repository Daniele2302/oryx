"""Simple rule-based sentiment analysis for finance news articles."""

from __future__ import annotations

import logging
import re
from typing import Any


logger = logging.getLogger("finance_news_pipeline")

POSITIVE_KEYWORDS = [
    "beat",
    "beats",
    "beats expectations",
    "raises guidance",
    "upgrade",
    "surges",
    "rises",
    "gains",
    "record",
    "growth",
    "strong demand",
    "profit rises",
    "revenue growth",
    "buyback",
]

NEGATIVE_KEYWORDS = [
    "missed earnings",
    "misses expectations",
    "cuts guidance",
    "downgrade",
    "falls",
    "plunges",
    "lawsuit",
    "investigation",
    "bankruptcy",
    "default",
    "layoffs",
    "profit warning",
    "loss",
    "weak demand",
]


def _article_text(article: dict[str, Any]) -> str:
    """Build text used for lightweight sentiment scoring."""
    if not isinstance(article, dict):
        return ""
    fields = ["title", "description", "summary", "clean_text"]
    return " ".join(str(article.get(field) or "") for field in fields).lower()


def _count_matches(text: str, keywords: list[str]) -> int:
    """Count word-bounded keyword matches."""
    count = 0
    for keyword in keywords:
        pattern = rf"(?<!\w){re.escape(keyword)}(?!\w)"
        if re.search(pattern, text):
            count += 1
    return count


def analyze_article_sentiment(article: dict[str, Any]) -> dict[str, Any]:
    """Assign a transparent sentiment label and score from -1.0 to 1.0."""
    if not isinstance(article, dict):
        return {}

    text = _article_text(article)
    positive = _count_matches(text, POSITIVE_KEYWORDS)
    negative = _count_matches(text, NEGATIVE_KEYWORDS)
    raw_score = positive - negative
    if article.get("risk_flag"):
        raw_score -= 1

    if raw_score > 0:
        label = "positive"
    elif raw_score < 0:
        label = "negative"
    else:
        label = "neutral"

    score = max(-1.0, min(1.0, raw_score / 4.0))
    article["sentiment_label"] = label
    article["sentiment_score"] = round(score, 3)
    return article


def analyze_sentiment(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply rule-based sentiment analysis to a list of articles."""
    analyzed: list[dict[str, Any]] = []
    for article in articles or []:
        try:
            result = analyze_article_sentiment(article)
            if result:
                analyzed.append(result)
        except Exception as exc:
            logger.warning("Skipping article after sentiment error: %s", exc)

    counts: dict[str, int] = {}
    for article in analyzed:
        label = str(article.get("sentiment_label") or "neutral")
        counts[label] = counts.get(label, 0) + 1
    logger.info("Sentiment distribution: %s", counts)
    return analyzed
