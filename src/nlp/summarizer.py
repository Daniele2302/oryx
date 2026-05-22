"""Summarization helpers that use the OpenAI API to create concise finance news summaries."""

from __future__ import annotations

from src.config import Settings, settings
from src.models import Article
from src.nlp.openai_client import enrich_article


def summarize_article(article: Article, runtime_settings: Settings = settings) -> str:
    """Return a neutral 2-4 sentence English summary without investment advice."""
    enrichment = enrich_article(article, runtime_settings=runtime_settings)
    return str(enrichment["summary"])
