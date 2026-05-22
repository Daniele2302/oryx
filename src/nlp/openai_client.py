"""OpenAI API client setup for summarization, sentiment, risk flags, and enrichment calls."""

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
    from openai import APIConnectionError, APIError, APITimeoutError, OpenAI, RateLimitError
except ImportError:  # pragma: no cover - allows non-OpenAI pipeline runs before install.
    OpenAI = None
    APIConnectionError = APIError = APITimeoutError = RateLimitError = RuntimeError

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


class OpenAIEnrichmentClient:
    """Small safe wrapper around OpenAI enrichment calls."""

    def __init__(self, runtime_settings: Settings = settings) -> None:
        self.settings = runtime_settings
        self.cache_path = self.settings.cache_dir / "openai_enrichment_cache.json"
        self.model = self.settings.openai_model
        self._client: OpenAI | None = None

        if self.settings.openai_api_key.strip() and OpenAI is not None:
            self._client = OpenAI(api_key=self.settings.openai_api_key)

    def enrich_article(self, article: Article) -> dict[str, Any]:
        """Return cached or newly generated OpenAI enrichment for an article."""
        cache = load_json_cache(self.cache_path) if self.settings.cache_enabled else {}
        cached = get_from_cache(cache, article.id)
        if isinstance(cached, dict):
            return _normalize_enrichment(cached)

        if OpenAI is None:
            return _development_placeholder(article, reason="openai_package_missing")

        if self._client is None or not self.model.strip():
            return _development_placeholder(article)

        try:
            raw_enrichment = self._request_enrichment(article)
            enrichment = _normalize_enrichment(raw_enrichment)
        except Exception as exc:
            logger.warning("OpenAI enrichment failed for article %s: %s", article.id, exc)
            return _development_placeholder(article, reason="openai_error")

        if self.settings.cache_enabled:
            set_in_cache(cache, article.id, enrichment)
            save_json_cache(self.cache_path, cache)

        return enrichment

    @retry(
        reraise=True,
        stop=stop_after_attempt(3),
        wait=wait_exponential(min=1, max=8),
        retry=retry_if_exception_type(
            (RateLimitError, APIConnectionError, APITimeoutError, APIError)
        ),
    )
    def _request_enrichment(self, article: Article) -> dict[str, Any]:
        """Call OpenAI and parse the JSON enrichment response."""
        if self._client is None:
            raise RuntimeError("OpenAI client is not configured.")

        response = self._client.chat.completions.create(
            model=self.model,
            temperature=0.1,
            response_format={"type": "json_object"},
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You enrich finance news metadata. Return only valid JSON. "
                        "Be neutral, concise, and informative. Never provide buy, sell, "
                        "hold, price-target, or investment-advice language."
                    ),
                },
                {
                    "role": "user",
                    "content": _build_user_prompt(article),
                },
            ],
        )

        content = response.choices[0].message.content or "{}"
        parsed = json.loads(content)
        return parsed if isinstance(parsed, dict) else {}


def enrich_article(article: Article, runtime_settings: Settings = settings) -> dict[str, Any]:
    """Convenience function for one-call cached article enrichment."""
    return OpenAIEnrichmentClient(runtime_settings=runtime_settings).enrich_article(article)


def _build_user_prompt(article: Article) -> str:
    """Build compact article context without full-page scraping or paywalled text."""
    return (
        "Analyze this finance news item using only the metadata below.\n"
        "Return JSON with exactly these keys: summary, sentiment, risk_flags, "
        "editorial_relevance.\n"
        "sentiment must be one of: positive, neutral, negative, mixed.\n"
        "risk_flags must use only this controlled list: "
        f"{', '.join(sorted(ALLOWED_RISK_FLAGS))}.\n"
        "editorial_relevance must be an integer from 0 to 100.\n"
        "Summary must be English, neutral, 2-4 sentences, and must not sound like "
        "investment advice or include buy/sell recommendations.\n\n"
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
    """Normalize OpenAI JSON into the controlled enrichment shape."""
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
        summary = "[DEV PLACEHOLDER] OpenAI enrichment was not available for this article."

    return {
        "summary": summary,
        "sentiment": sentiment,
        "risk_flags": list(dict.fromkeys(risk_flags)),
        "editorial_relevance": editorial_relevance,
    }


def _development_placeholder(article: Article, reason: str = "missing_openai_config") -> dict[str, Any]:
    """Return a clearly marked placeholder when OpenAI enrichment is unavailable."""
    title = article.title or "Untitled article"
    return {
        "summary": (
            "[DEV PLACEHOLDER] OpenAI enrichment was skipped because "
            f"{reason}. Article: {title}"
        ),
        "sentiment": "neutral",
        "risk_flags": [],
        "editorial_relevance": DEFAULT_EDITORIAL_RELEVANCE,
    }
