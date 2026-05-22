"""Categorization helpers for assigning finance topics and market themes to articles."""

from __future__ import annotations

import re
from dataclasses import replace

from src.models import Article
from src.processing.clean_text import normalize_whitespace

TOP_PICKS = "TOP PICKS"
AI_STOCKS = "AI STOCKS"
DEALS = "DEALS"
ALPHA_SCORE = "ALPHA SCORE"
RISK_ALERTS = "RISK ALERTS"
DAILY_BRIEF = "DAILY BRIEF"

AI_KEYWORDS = (
    "ai",
    "artificial intelligence",
    "chips",
    "semiconductors",
    "data centers",
    "data center",
    "nvidia",
    "cloud",
)
DEAL_KEYWORDS = (
    "acquisition",
    "merger",
    "buyout",
    "funding",
    "private equity",
    "venture capital",
    "ipo",
)
RISK_KEYWORDS = (
    "lawsuit",
    "probe",
    "investigation",
    "fraud",
    "bankruptcy",
    "downgrade",
    "default",
    "warning",
    "warns",
)
DAILY_BRIEF_KEYWORDS = (
    "fed",
    "ecb",
    "inflation",
    "rates",
    "bonds",
    "oil",
    "dollar",
    "euro",
    "gdp",
    "commodities",
)
ALPHA_SCORE_KEYWORDS = (
    "earnings beat",
    "guidance raised",
    "raises guidance",
    "record revenue",
    "surges",
    "rallies",
    "upgrade",
)
TOP_PICK_KEYWORDS = (
    "market moving",
    "breakout",
    "strong demand",
    "profit jumps",
    "shares rise",
)


def categorize_article(article: Article) -> Article:
    """Return a copy of an article assigned to one rule-based section."""
    text = _article_text(article)

    if _contains_any(text, RISK_KEYWORDS):
        section = RISK_ALERTS
    elif _contains_any(text, DEAL_KEYWORDS):
        section = DEALS
    elif _contains_any(text, AI_KEYWORDS):
        section = AI_STOCKS
    elif _contains_any(text, DAILY_BRIEF_KEYWORDS):
        section = DAILY_BRIEF
    elif _contains_any(text, ALPHA_SCORE_KEYWORDS):
        section = ALPHA_SCORE
    elif _contains_any(text, TOP_PICK_KEYWORDS) or _is_market_relevant(article):
        section = TOP_PICKS
    else:
        section = DAILY_BRIEF

    topics = _append_unique(article.topics, section.lower())
    return replace(article, section=section, topics=topics)


def _article_text(article: Article) -> str:
    """Return compact lowercase text for category matching."""
    return normalize_whitespace(
        " ".join(
            value
            for value in (
                article.title,
                article.description,
                article.summary,
                " ".join(article.companies),
                " ".join(article.tickers),
            )
            if value
        )
    ).casefold()


def _contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    """Return whether text includes any keyword."""
    return any(_keyword_matches(text, keyword) for keyword in keywords)


def _keyword_matches(text: str, keyword: str) -> bool:
    """Return whether text contains a keyword as words, not inside unrelated words."""
    escaped = re.escape(keyword.casefold())
    pattern = escaped.replace(r"\ ", r"\s+")
    return re.search(rf"(?<!\w){pattern}(?!\w)", text) is not None


def _is_market_relevant(article: Article) -> bool:
    """Return whether an article has enough market metadata for the top-picks fallback."""
    return bool(article.tickers or article.companies)


def _append_unique(values: list[str], value: str) -> list[str]:
    """Append one value to a list without duplicates."""
    existing = {item.casefold() for item in values}
    if value.casefold() in existing:
        return list(values)
    return [*values, value]
