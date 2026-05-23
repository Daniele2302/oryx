"""Sentiment enrichment helpers for article-level market tone analysis using the Gemini API."""

from __future__ import annotations

from src.config import Settings, settings
from src.models import Article
from src.nlp.gemini_client import enrich_article


def classify_sentiment(article: Article, runtime_settings: Settings = settings) -> str:
    """Classify article sentiment as positive, neutral, negative, or mixed."""
    enrichment = enrich_article(article, runtime_settings=runtime_settings)
    return str(enrichment["sentiment"])
