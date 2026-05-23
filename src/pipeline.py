"""Pipeline orchestration entry points for collection, processing, enrichment, scoring, and export."""

from __future__ import annotations

import logging
import sys
import time
from dataclasses import replace
from pathlib import Path

if __package__ is None or __package__ == "":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import Settings
from src.connectors.base import BaseConnector
from src.connectors.registry import build_enabled_connectors
from src.models import Article, utc_now_iso
from src.nlp.gemini_client import GeminiEnrichmentClient
from src.output.export_csv import export_articles_csv
from src.output.export_html import export_daily_brief_html
from src.output.export_json import export_articles_json
from src.processing.categorization import categorize_article
from src.processing.clean_text import clean_article_text
from src.processing.deduplicate import deduplicate_articles
from src.processing.language_filter import filter_english_articles
from src.processing.normalize import normalize_articles
from src.processing.ticker_extraction import enrich_tickers_and_companies
from src.scoring.alpha_score import calculate_alpha_score
from src.utils.logging_utils import configure_logging


def run_pipeline() -> list[Article]:
    """Run the local finance news pipeline and return final Article objects."""
    runtime_settings = Settings.from_env()
    logger = configure_logging(
        log_dir=runtime_settings.logs_dir,
        log_level=runtime_settings.log_level,
    )
    logger.info("Starting finance news pipeline")
    logger.info("Project root: %s", runtime_settings.project_root)
    logger.info("Output directory: %s", runtime_settings.output_dir)

    connectors = _build_connectors(runtime_settings, logger)
    logger.info("Initialized %s connectors", len(connectors))

    raw_articles = _fetch_raw_articles(connectors, logger)
    logger.info("Fetched %s raw articles", len(raw_articles))

    articles = normalize_articles(raw_articles)
    logger.info("Normalized %s articles", len(articles))

    articles = [clean_article_text(article) for article in articles]
    logger.info("Cleaned text for %s articles", len(articles))

    articles = filter_english_articles(articles)
    logger.info("English filter retained %s articles", len(articles))

    articles = deduplicate_articles(articles)
    logger.info("Deduplication retained %s articles", len(articles))

    articles = [enrich_tickers_and_companies(article) for article in articles]
    logger.info("Extracted tickers and companies for %s articles", len(articles))

    articles = [categorize_article(article) for article in articles]
    logger.info("Categorized %s articles", len(articles))

    articles = _interleave_by_source(articles)
    logger.info("Interleaved articles by source for broader source coverage")

    articles = articles[: runtime_settings.max_articles_per_run]
    logger.info(
        "Limited final candidate set to %s articles",
        runtime_settings.max_articles_per_run,
    )

    articles = _maybe_enrich_with_gemini(articles, runtime_settings, logger)
    articles = _score_articles(articles)
    logger.info("Calculated experimental news scores for %s articles", len(articles))

    csv_path = export_articles_csv(articles, output_dir=runtime_settings.output_dir)
    json_path = export_articles_json(articles, output_dir=runtime_settings.output_dir)
    html_path = export_daily_brief_html(articles, output_dir=runtime_settings.output_dir)
    logger.info("Exported CSV: %s", csv_path)
    logger.info("Exported JSON: %s", json_path)
    logger.info("Exported HTML: %s", html_path)
    logger.info("Pipeline completed with %s final articles", len(articles))

    return articles


def _build_connectors(runtime_settings: Settings, logger: logging.Logger) -> list[BaseConnector]:
    """Instantiate data connectors for this run."""
    logger.info("Enabled sources from config: %s", ", ".join(runtime_settings.enabled_sources))
    return build_enabled_connectors(runtime_settings, logger=logger)


def _fetch_raw_articles(
    connectors: list[BaseConnector],
    logger: logging.Logger,
) -> list[Article]:
    """Fetch articles from connectors while containing source-specific failures."""
    raw_articles: list[Article] = []

    for connector in connectors:
        try:
            articles = connector.fetch()
        except Exception as exc:
            logger.warning(
                "Connector %s failed and will be skipped: %s",
                connector.source_name,
                exc,
            )
            continue

        logger.info("Connector %s returned %s articles", connector.source_name, len(articles))
        raw_articles.extend(articles)

    return raw_articles


def _maybe_enrich_with_gemini(
    articles: list[Article],
    runtime_settings: Settings,
    logger: logging.Logger,
) -> list[Article]:
    """Apply Gemini enrichment only when an API key is available."""
    if not runtime_settings.gemini_api_key.strip():
        logger.info("GEMINI_API_KEY is not set; using snippet-based development summaries")
        return [_apply_snippet_summary(article) for article in articles]

    if not runtime_settings.gemini_model.strip():
        logger.warning("GEMINI_API_KEY is set but GEMINI_MODEL is missing; enrichment will use placeholders")

    client = GeminiEnrichmentClient(runtime_settings=runtime_settings)
    enriched_articles: list[Article] = []
    max_llm_articles = runtime_settings.max_llm_articles_per_run
    attempted_llm_articles = 0

    for index, article in enumerate(articles):
        if index >= max_llm_articles:
            enriched_articles.append(article)
            continue

        attempted_llm_articles += 1
        enrichment = client.enrich_article(article)
        if "gemini_quota_or_billing_error" in enrichment["summary"]:
            logger.warning(
                "Gemini quota or billing is unavailable; stopping AI enrichment for the rest of this run"
            )
            enriched_articles.append(
                replace(
                    article,
                    summary=enrichment["summary"],
                    sentiment=enrichment["sentiment"],
                    risk_flags=enrichment["risk_flags"],
                    processed_at=utc_now_iso(),
                )
            )
            enriched_articles.extend(
                _apply_snippet_summary(remaining_article)
                for remaining_article in articles[index + 1 :]
            )
            break

        enriched_articles.append(
            replace(
                article,
                summary=enrichment["summary"],
                sentiment=enrichment["sentiment"],
                risk_flags=enrichment["risk_flags"],
                processed_at=utc_now_iso(),
            )
        )

        if runtime_settings.gemini_request_delay_seconds > 0 and index < max_llm_articles - 1:
            time.sleep(runtime_settings.gemini_request_delay_seconds)

    logger.info(
        "Gemini enrichment attempted for up to %s articles; processed %s",
        max_llm_articles,
        attempted_llm_articles,
    )
    return enriched_articles


def _apply_snippet_summary(article: Article) -> Article:
    """Populate a clearly marked local fallback summary from legal metadata only."""
    snippet = article.description or article.title
    summary = (
        "[SNIPPET SUMMARY - NOT AI] "
        f"{snippet} "
        "This fallback uses only available source metadata and is not investment advice."
    )
    return replace(
        article,
        summary=summary,
        sentiment=article.sentiment or "neutral",
        risk_flags=article.risk_flags or [],
        processed_at=utc_now_iso(),
    )


def _interleave_by_source(articles: list[Article]) -> list[Article]:
    """Interleave articles by source so one feed does not dominate the final brief."""
    grouped: dict[str, list[Article]] = {}
    for article in articles:
        grouped.setdefault(article.source, []).append(article)

    interleaved: list[Article] = []
    while any(grouped.values()):
        for source in list(grouped):
            if grouped[source]:
                interleaved.append(grouped[source].pop(0))

    return interleaved


def _score_articles(articles: list[Article]) -> list[Article]:
    """Calculate experimental news scores and stamp processed timestamps."""
    scored_articles: list[Article] = []
    for article in articles:
        scored_articles.append(
            replace(
                article,
                alpha_score=calculate_alpha_score(article),
                processed_at=article.processed_at or utc_now_iso(),
            )
        )
    return scored_articles


if __name__ == "__main__":
    run_pipeline()
