"""Risk flag enrichment helpers for identifying finance, regulatory, and operational signals."""

from __future__ import annotations

from src.config import Settings, settings
from src.models import Article
from src.nlp.gemini_client import ALLOWED_RISK_FLAGS, enrich_article


def identify_risk_flags(article: Article, runtime_settings: Settings = settings) -> list[str]:
    """Identify controlled risk flags for an article."""
    enrichment = enrich_article(article, runtime_settings=runtime_settings)
    return [
        flag
        for flag in enrichment["risk_flags"]
        if isinstance(flag, str) and flag in ALLOWED_RISK_FLAGS
    ]
