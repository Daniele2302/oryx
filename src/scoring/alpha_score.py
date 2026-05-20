"""Experimental alpha score for ranking finance news by informational relevance.

Alpha Score is not investment advice, not a buy/sell/hold recommendation, and
not a prediction of future stock performance. It is only an experimental news
relevance score used to organize articles.
"""

from __future__ import annotations

import logging
import re
from datetime import datetime, timezone
from typing import Any

import pandas as pd


logger = logging.getLogger("finance_news_pipeline")

ALPHA_SCORE_DISCLAIMER = (
    "Experimental news relevance score for ranking and filtering articles. "
    "Not investment advice. Not a buy/sell/hold recommendation."
)

EARNINGS_EVENTS = [
    "earnings",
    "revenue",
    "eps",
    "profit",
    "margin",
    "guidance",
    "beat estimates",
    "missed estimates",
    "raises guidance",
    "cuts guidance",
]
ANALYST_EVENTS = ["upgrade", "downgrade", "analyst rating", "price target", "initiated coverage"]
CAPITAL_MARKET_EVENTS = ["ipo", "buyback", "dividend", "share repurchase", "secondary offering", "debt offering"]
DEAL_EVENTS = [
    "merger",
    "acquisition",
    "takeover",
    "buyout",
    "private equity",
    "venture capital",
    "funding round",
    "strategic investment",
]
MACRO_EVENTS = [
    "federal reserve",
    "ecb",
    "interest rates",
    "inflation",
    "cpi",
    "jobs report",
    "gdp",
    "treasury yields",
]
AI_TECH_EVENTS = [
    "artificial intelligence",
    "generative ai",
    "semiconductor",
    "gpu",
    "data center",
    "cloud ai",
]


def clamp_score(value: float, min_value: float = 0.0, max_value: float = 100.0) -> float:
    """Clamp a score to the configured range."""
    return max(min_value, min(max_value, float(value)))


def _safe_text(value: Any) -> str:
    """Return a stripped lowercase text value."""
    if value is None:
        return ""
    return str(value).strip().lower()


def _article_text(article: dict[str, Any]) -> str:
    """Combine text fields for event scoring."""
    fields = ["title", "summary", "description", "clean_text"]
    return " ".join(_safe_text(article.get(field)) for field in fields if article.get(field))


def _has_keyword(text: str, keyword: str) -> bool:
    """Match a keyword or phrase with word boundaries."""
    pattern = rf"(?<!\w){re.escape(keyword.lower())}(?!\w)"
    return re.search(pattern, text) is not None


def _count_keywords(text: str, keywords: list[str]) -> int:
    """Count event keyword matches."""
    return sum(1 for keyword in keywords if _has_keyword(text, keyword))


def get_source_score(article: dict[str, Any]) -> float:
    """Score source relevance using simple editable rules."""
    source = _safe_text(article.get("source"))
    source_type = _safe_text(article.get("source_type"))

    if any(name in source for name in ["federal reserve", "ecb", "european central bank", "bis"]):
        return 12.0
    if "yahoo finance" in source:
        return 10.0
    if source_type in {"finance_api", "rss"}:
        return 10.0
    if source_type == "gdelt":
        return 6.0
    return 3.0


def get_category_score(article: dict[str, Any]) -> float:
    """Score the article's assigned category."""
    category_scores = {
        "RISK ALERTS": 8.0,
        "AI STOCKS": 14.0,
        "DEALS": 13.0,
        "ALPHA SCORE": 15.0,
        "DAILY BRIEF": 10.0,
        "TOP PICKS": 10.0,
    }
    return category_scores.get(str(article.get("category") or "").upper(), 5.0)


def get_sentiment_component(article: dict[str, Any]) -> float:
    """Convert sentiment score from -1.0..1.0 into a relevance adjustment."""
    try:
        sentiment_score = float(article.get("sentiment_score") or 0.0)
    except (TypeError, ValueError):
        sentiment_score = 0.0
    return max(-1.0, min(1.0, sentiment_score)) * 8.0


def get_entity_score(article: dict[str, Any]) -> float:
    """Reward articles with ticker/company context."""
    tickers = article.get("tickers") if isinstance(article.get("tickers"), list) else []
    companies = article.get("companies") if isinstance(article.get("companies"), list) else []
    score = 0.0
    if tickers:
        score += 8.0
    if companies:
        score += 5.0
    if tickers and companies:
        score += 2.0
    return score


def get_event_importance_score(article: dict[str, Any]) -> float:
    """Score important finance event keywords."""
    text = _article_text(article)
    if not text:
        return 0.0

    major_matches = (
        _count_keywords(text, EARNINGS_EVENTS)
        + _count_keywords(text, DEAL_EVENTS)
        + _count_keywords(text, AI_TECH_EVENTS)
    )
    normal_matches = (
        _count_keywords(text, ANALYST_EVENTS)
        + _count_keywords(text, CAPITAL_MARKET_EVENTS)
        + _count_keywords(text, MACRO_EVENTS)
    )

    if major_matches >= 2:
        return 15.0
    if major_matches == 1:
        return 10.0
    if normal_matches >= 2:
        return 8.0
    if normal_matches == 1:
        return 5.0
    return 0.0


def get_risk_adjustment(article: dict[str, Any]) -> float:
    """Apply informational risk penalties without removing risk articles."""
    if not bool(article.get("risk_flag")):
        return 0.0

    reason = _safe_text(article.get("risk_reason"))
    adjustment = -12.0
    severe_words = ["bankruptcy", "default", "fraud", "sec probe", "investigation"]
    moderate_words = ["downgrade", "layoffs", "guidance cut"]
    if any(word in reason for word in severe_words):
        adjustment -= 8.0
    if any(word in reason for word in moderate_words):
        adjustment -= 4.0
    return adjustment


def get_text_quality_score(article: dict[str, Any]) -> float:
    """Reward records with enough metadata to inspect and summarize."""
    score = 0.0
    if article.get("title"):
        score += 2.0
    if article.get("url"):
        score += 2.0
    if len(str(article.get("summary") or "")) > 80:
        score += 4.0
    if article.get("clean_text") or article.get("description"):
        score += 3.0
    if len(str(article.get("summary") or article.get("description") or "")) < 30:
        score -= 2.0
    return score


def get_freshness_score(article: dict[str, Any]) -> float:
    """Reward recently published articles when a timestamp is available."""
    published_at = article.get("published_at")
    if not published_at:
        return 2.0

    try:
        parsed = pd.to_datetime(published_at, utc=True, errors="coerce")
    except Exception:
        return 2.0
    if pd.isna(parsed):
        return 2.0

    now = datetime.now(timezone.utc)
    age_hours = (now - parsed.to_pydatetime()).total_seconds() / 3600
    if age_hours <= 24:
        return 6.0
    if age_hours <= 72:
        return 4.0
    if age_hours <= 168:
        return 3.0
    return 1.0


def build_alpha_score_explanation(article: dict[str, Any], components: dict[str, float]) -> str:
    """Build a short explanation for the experimental score."""
    reasons: list[str] = []
    if components.get("source_score", 0) >= 10:
        reasons.append("source relevance")
    if components.get("category_score", 0) >= 13:
        reasons.append(f"{article.get('category')} category")
    if components.get("entity_score", 0) > 0:
        reasons.append("ticker/company match")
    if components.get("sentiment_component", 0) > 0:
        reasons.append("positive sentiment")
    elif components.get("sentiment_component", 0) < 0:
        reasons.append("negative sentiment")
    if components.get("event_importance_score", 0) > 0:
        reasons.append("event keywords")
    if components.get("risk_adjustment", 0) < 0:
        reasons.append("risk flag reduced it")
    if not reasons:
        reasons.append("baseline article relevance")
    return ", ".join(str(reason) for reason in reasons) + "."


def compute_article_alpha_score(article: dict[str, Any]) -> dict[str, Any]:
    """Compute and attach the experimental alpha score for one article."""
    if not isinstance(article, dict):
        return {}

    components = {
        "base_score": 40.0,
        "source_score": get_source_score(article),
        "category_score": get_category_score(article),
        "sentiment_component": get_sentiment_component(article),
        "entity_score": get_entity_score(article),
        "event_importance_score": get_event_importance_score(article),
        "risk_adjustment": get_risk_adjustment(article),
        "text_quality_score": get_text_quality_score(article),
        "freshness_score": get_freshness_score(article),
    }
    score = clamp_score(sum(components.values()))
    article["alpha_score"] = round(score, 2)
    article["alpha_score_components"] = components
    article["alpha_score_reason"] = build_alpha_score_explanation(article, components)
    return article


def compute_alpha_scores(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Compute alpha scores for articles without crashing the pipeline."""
    scored: list[dict[str, Any]] = []
    for article in articles or []:
        try:
            result = compute_article_alpha_score(article)
            if result:
                scored.append(result)
        except Exception as exc:
            logger.warning("Skipping article after alpha score error: %s", exc)

    scores = [float(article.get("alpha_score") or 0.0) for article in scored]
    if scores:
        logger.info(
            "Alpha score stats | min: %.2f | max: %.2f | avg: %.2f",
            min(scores),
            max(scores),
            sum(scores) / len(scores),
        )
    logger.info(ALPHA_SCORE_DISCLAIMER)
    return scored


def sort_articles_for_output(articles: list[dict[str, Any]], limit: int = 40) -> list[dict[str, Any]]:
    """Sort articles for future outputs by alpha score, preserving risk visibility."""
    sorted_articles = sorted(
        articles or [],
        key=lambda article: (
            float(article.get("alpha_score") or 0.0),
            str(article.get("published_at") or ""),
        ),
        reverse=True,
    )
    return sorted_articles[: max(0, limit)]
