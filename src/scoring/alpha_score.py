"""Experimental editorial news scoring for ranking article relevance."""

from __future__ import annotations

from src.models import Article

SECTION_BASE_SCORES = {
    "TOP PICKS": 70,
    "AI STOCKS": 65,
    "DEALS": 60,
    "DAILY BRIEF": 55,
    "RISK ALERTS": 50,
    "ALPHA SCORE": 60,
}

SENTIMENT_ADJUSTMENTS = {
    "positive": 10,
    "neutral": 0,
    "mixed": -5,
    "negative": -10,
}


def calculate_alpha_score(article: Article) -> float:
    """Calculate a 0-100 Experimental News Score for editorial prioritization.

    This is a transparent prototype signal for sorting and review workflows.
    It is not an investment recommendation, a price forecast, or a prediction
    of future returns.
    """
    section = (article.section or "DAILY BRIEF").upper()
    sentiment = (article.sentiment or "neutral").lower()

    score = SECTION_BASE_SCORES.get(section, SECTION_BASE_SCORES["DAILY BRIEF"])
    score += SENTIMENT_ADJUSTMENTS.get(sentiment, 0)
    score -= min(len(article.risk_flags) * 5, 25)

    if article.tickers or article.companies:
        score += 5

    return float(max(0, min(100, score)))
