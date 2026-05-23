"""Gemini API client setup for summarization, sentiment, risk flags, and enrichment calls."""

from __future__ import annotations

import json
import logging
from typing import Any

from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from src.config import Settings, settings
from src.models import Article
from src.utils.cache import get_from_cache, load_json_cache, save_json_cache, set_in_cache

logger = logging.getLogger("finance_news_pipeline")

try:
    from google import genai
    from google.genai import errors as genai_errors
    from google.genai import types
except ImportError:  # pragma: no cover - allows non-Gemini pipeline runs before install.
    genai = None
    genai_errors = None
    types = None

ALLOWED_SENTIMENTS = {"positive", "neutral", "negative", "mixed"}
ALLOWED_RISK_FLAGS = {
    "legal_risk",
    "regulatory_risk",
    "earnings_risk",
    "valuation_risk",
    "debt_risk",
    "macro_risk",
    "geopolitical_risk",
    "liquidity_risk",
    "fraud_risk",
    "bankruptcy_risk",
}
DEFAULT_EDITORIAL_RELEVANCE = 50


def _retryable_exceptions() -> tuple[type[BaseException], ...]:
    """Return Gemini exception types that are safe to retry."""
    if genai_errors is None:
        return (RuntimeError,)

    retryable: list[type[BaseException]] = []
    for name in ("ServerError", "APIError"):
        error_type = getattr(genai_errors, name, None)
        if isinstance(error_type, type):
            retryable.append(error_type)

    return tuple(retryable) or (RuntimeError,)


RETRYABLE_GEMINI_EXCEPTIONS = _retryable_exceptions()


class GeminiEnrichmentClient:
    """Small safe wrapper around Gemini enrichment calls."""

    def __init__(self, runtime_settings: Settings = settings) -> None:
        self.settings = runtime_settings
        self.cache_path = self.settings.cache_dir / "gemini_enrichment_cache.json"
        self.model = self.settings.gemini_model
        self._client: Any | None = None

        if self.settings.gemini_api_key.strip() and genai is not None:
            self._client = genai.Client(api_key=self.settings.gemini_api_key)

    def enrich_article(self, article: Article) -> dict[str, Any]:
        """Return cached or newly generated Gemini enrichment for an article."""
        cache = load_json_cache(self.cache_path) if self.settings.cache_enabled else {}
        cached = get_from_cache(cache, article.id)
        if isinstance(cached, dict):
            return _normalize_enrichment(cached)

        if genai is None:
            return _development_placeholder(article, reason="gemini_package_missing")

        if self._client is None or not self.model.strip():
            return _development_placeholder(article, reason="missing_gemini_config")

        try:
            raw_enrichment = self._request_enrichment(article)
            enrichment = _normalize_enrichment(raw_enrichment)
        except Exception as exc:
            logger.warning("Gemini enrichment failed for article %s: %s", article.id, exc)
            if _is_quota_error(exc):
                return _development_placeholder(article, reason="gemini_quota_or_billing_error")
            return _development_placeholder(article, reason="gemini_error")

        if self.settings.cache_enabled:
            set_in_cache(cache, article.id, enrichment)
            save_json_cache(self.cache_path, cache)

        return enrichment

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=8),
        retry=retry_if_exception_type(RETRYABLE_GEMINI_EXCEPTIONS),
    )
    def _request_enrichment(self, article: Article) -> dict[str, Any]:
        """Call Gemini and parse the JSON enrichment response."""
        if self._client is None:
            raise RuntimeError("Gemini client is not configured.")

        config = None
        if types is not None:
            config = types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            )

        response = self._client.models.generate_content(
            model=self.model,
            contents=_build_user_prompt(article),
            config=config,
        )

        parsed = json.loads(response.text or "{}")
        return parsed if isinstance(parsed, dict) else {}


def enrich_article(article: Article, runtime_settings: Settings = settings) -> dict[str, Any]:
    """Convenience function for one-call cached article enrichment."""
    return GeminiEnrichmentClient(runtime_settings=runtime_settings).enrich_article(article)


def _build_user_prompt(article: Article) -> str:
    """Build compact article context without full-page scraping or paywalled text."""
    return (
        "You enrich finance news metadata. Return only valid JSON with exactly these keys: "
        "summary, sentiment, risk_flags, editorial_relevance.\n"
        "sentiment must be one of: positive, neutral, negative, mixed.\n"
        "risk_flags must use only this controlled list: "
        f"{', '.join(sorted(ALLOWED_RISK_FLAGS))}.\n"
        "editorial_relevance must be an integer from 0 to 100.\n"
        "Summary must be English, neutral, 2-4 sentences, and must not sound like "
        "investment advice or include buy, sell, hold, price-target, or recommendation language.\n"
        "Use only the article metadata below. Do not infer facts not supported by the metadata.\n\n"
        f"{_compact_article_text(article)}"
    )


def _compact_article_text(article: Article) -> str:
    """Return compact legal article metadata for AI enrichment."""
    parts = [
        ("Title", article.title),
        ("Source", article.source),
        ("Published", article.published_at),
        ("Description", article.description),
        ("Tickers", ", ".join(article.tickers) if article.tickers else None),
        ("Companies", ", ".join(article.companies) if article.companies else None),
        ("Topics", ", ".join(article.topics) if article.topics else None),
    ]
    lines = [f"{label}: {value}" for label, value in parts if value]

    if article.content:
        compact_content = " ".join(article.content.split())
        if len(compact_content) <= 1200:
            lines.append(f"Short legally available content: {compact_content}")

    return "\n".join(lines)


def _normalize_enrichment(data: dict[str, Any]) -> dict[str, Any]:
    """Normalize Gemini JSON into the controlled enrichment shape."""
    sentiment = str(data.get("sentiment", "neutral")).strip().lower()
    if sentiment not in ALLOWED_SENTIMENTS:
        sentiment = "neutral"

    raw_flags = data.get("risk_flags", [])
    if not isinstance(raw_flags, list):
        raw_flags = []
    risk_flags = [
        flag
        for flag in (str(value).strip().lower() for value in raw_flags)
        if flag in ALLOWED_RISK_FLAGS
    ]

    try:
        editorial_relevance = int(data.get("editorial_relevance", DEFAULT_EDITORIAL_RELEVANCE))
    except (TypeError, ValueError):
        editorial_relevance = DEFAULT_EDITORIAL_RELEVANCE
    editorial_relevance = max(0, min(100, editorial_relevance))

    summary = str(data.get("summary", "")).strip()
    if not summary:
        summary = "[DEV PLACEHOLDER] Gemini enrichment was not available for this article."

    return {
        "summary": summary,
        "sentiment": sentiment,
        "risk_flags": list(dict.fromkeys(risk_flags)),
        "editorial_relevance": editorial_relevance,
    }


def _development_placeholder(article: Article, reason: str = "missing_gemini_config") -> dict[str, Any]:
    """Return a clearly marked placeholder when Gemini enrichment is unavailable."""
    title = article.title or "Untitled article"
    return {
        "summary": (
            "[DEV PLACEHOLDER] Gemini enrichment was skipped because "
            f"{reason}. Article: {title}"
        ),
        "sentiment": "neutral",
        "risk_flags": [],
        "editorial_relevance": DEFAULT_EDITORIAL_RELEVANCE,
    }


def _is_quota_error(exc: Exception) -> bool:
    """Return whether an error likely indicates Gemini quota or billing exhaustion."""
    text = str(exc).lower()
    return any(token in text for token in ("quota", "billing", "resource_exhausted", "429"))
