"""Top-level orchestration placeholder for the finance news pipeline."""

from __future__ import annotations

import pandas as pd

from src.connectors.gdelt_connector import fetch_default_gdelt_finance_articles
from src.connectors.rss_connector import fetch_multiple_rss_feeds
from src.connectors.yahoo_finance_connector import fetch_yahoo_finance_rss
from src.config import Settings, get_settings
from src.logging_config import setup_logging
from src.nlp.categorization import categorize_articles
from src.nlp.risk_detection import detect_risks
from src.nlp.sentiment import analyze_sentiment
from src.nlp.summarization import summarize_articles
from src.output.exporters import export_all_outputs, prepare_public_dataframe
from src.processing.cleaning import clean_articles
from src.processing.deduplication import deduplicate_articles
from src.processing.entity_extraction import enrich_articles_entities
from src.processing.language_filter import filter_english_articles
from src.processing.normalization import articles_to_dataframe, get_article_schema, normalize_articles
from src.scoring.alpha_score import compute_alpha_scores, sort_articles_for_output


EXPECTED_COLUMNS = get_article_schema()
GENERIC_FINANCE_RSS_FEEDS = [
    {
        "name": "Federal Reserve",
        "url": "https://www.federalreserve.gov/feeds/press_all.xml",
    },
    {
        "name": "European Central Bank",
        "url": "https://www.ecb.europa.eu/rss/press.html",
    },
]


def _integration_status(settings: Settings) -> dict[str, bool]:
    """Return availability flags for optional external integrations."""
    return {
        "Marketaux": settings.has_marketaux(),
        "Finnhub": settings.has_finnhub(),
        "Alpha Vantage": settings.has_alpha_vantage(),
        "Financial Modeling Prep": settings.has_fmp(),
        "Hugging Face API": settings.has_huggingface_api(),
        "Gemini": settings.has_gemini(),
        "Groq": settings.has_groq(),
        "OpenRouter": settings.has_openrouter(),
    }


def run_pipeline() -> pd.DataFrame:
    """Run a simple public-metadata ingestion test.

    The pipeline currently collects public metadata/snippets only, then
    normalizes, filters, cleans, deduplicates, enriches records with simple
    ticker/company matches, flags keyword risks, and assigns rule-based
    categories, summarizes them, assigns sentiment, and computes an experimental
    non-advice relevance score. Final exports are intentionally not implemented
    yet.
    """
    settings = get_settings()
    logger = setup_logging(settings)

    logger.info("Finance news pipeline started.")
    logger.info("Project root: %s", settings.project_root)
    logger.info("Default language: %s", settings.default_language)
    logger.info("Max articles per run: %s", settings.max_articles_per_run)

    for integration, available in _integration_status(settings).items():
        status = "available" if available else "unavailable"
        logger.info("Optional integration %s: %s", integration, status)

    raw_articles: list[dict] = []
    logger.info("Starting public metadata ingestion.")

    if settings.enable_yahoo_finance:
        yahoo_articles = fetch_yahoo_finance_rss(
            max_items=settings.default_rss_max_items,
            timeout=settings.request_timeout_seconds,
        )
        raw_articles.extend(yahoo_articles)
    else:
        logger.info("Yahoo Finance RSS connector is disabled.")

    if settings.enable_gdelt:
        gdelt_articles = fetch_default_gdelt_finance_articles(
            max_records=settings.default_gdelt_max_records,
            timeout=settings.request_timeout_seconds,
            timespan=settings.default_gdelt_timespan,
        )
        raw_articles.extend(gdelt_articles)
    else:
        logger.info("GDELT connector is disabled.")

    if settings.enable_rss:
        rss_articles = fetch_multiple_rss_feeds(
            feeds=GENERIC_FINANCE_RSS_FEEDS,
            max_items_per_feed=settings.default_rss_max_items,
            timeout=settings.request_timeout_seconds,
        )
        raw_articles.extend(rss_articles)
    else:
        logger.info("Generic RSS connector is disabled.")

    normalized_articles = normalize_articles(raw_articles)
    english_articles = filter_english_articles(
        normalized_articles,
        default_language=settings.default_language,
    )
    cleaned_articles = clean_articles(english_articles)
    deduplicated_articles = deduplicate_articles(cleaned_articles)
    enriched_articles = enrich_articles_entities(deduplicated_articles)
    risk_checked_articles = detect_risks(enriched_articles)
    categorized_articles = categorize_articles(risk_checked_articles)
    summarized_articles = summarize_articles(categorized_articles, settings)
    sentiment_articles = analyze_sentiment(summarized_articles)
    scored_articles = compute_alpha_scores(sentiment_articles)
    final_articles = sort_articles_for_output(
        scored_articles,
        limit=getattr(settings, "max_articles_per_run", 40),
    )
    internal_df = articles_to_dataframe(final_articles)
    public_df = prepare_public_dataframe(internal_df)
    export_paths = export_all_outputs(public_df, settings)
    public_df.attrs["export_paths"] = export_paths

    articles_with_tickers = sum(1 for article in final_articles if article.get("tickers"))
    articles_with_companies = sum(1 for article in final_articles if article.get("companies"))
    risk_flagged_articles = sum(1 for article in final_articles if article.get("risk_flag"))
    articles_with_summaries = sum(1 for article in final_articles if article.get("summary"))

    logger.info("Collected raw articles: %s", len(raw_articles))
    logger.info("Normalized articles: %s", len(normalized_articles))
    logger.info("English articles: %s", len(english_articles))
    logger.info("Cleaned articles: %s", len(cleaned_articles))
    logger.info("Deduplicated articles: %s", len(deduplicated_articles))
    logger.info("Scored articles before final limit: %s", len(scored_articles))
    logger.info("Final selected articles: %s", len(final_articles))
    logger.info("Articles with tickers: %s", articles_with_tickers)
    logger.info("Articles with companies: %s", articles_with_companies)
    logger.info("Risk flagged articles: %s", risk_flagged_articles)
    logger.info("Articles with summaries: %s", articles_with_summaries)
    if final_articles:
        category_counts = public_df["category"].value_counts(dropna=False)
        for category, count in category_counts.items():
            logger.info("Final category '%s': %s", category, count)
    if not public_df.empty and "source_type" in public_df:
        for source_type, count in public_df["source_type"].value_counts(dropna=False).items():
            logger.info("Final articles from source_type '%s': %s", source_type, count)
    for export_type, export_path in export_paths.items():
        logger.info("%s export path: %s", export_type.upper(), export_path)

    logger.info("Finance news pipeline executed successfully.")
    return public_df
