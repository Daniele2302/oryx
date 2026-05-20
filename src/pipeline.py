"""Top-level orchestration placeholder for the finance news pipeline."""

from __future__ import annotations

import pandas as pd

from src.connectors.gdelt_connector import fetch_default_gdelt_finance_articles
from src.connectors.macro_feeds_connector import fetch_macro_rss_sources
from src.connectors.rss_connector import fetch_multiple_rss_feeds
from src.connectors.source_registry import get_all_sources, get_sources_by_group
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
DEDICATED_CONNECTOR_SOURCE_NAMES = {"Yahoo Finance"}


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


def _source_to_feed(source: dict, settings: Settings) -> dict[str, str | int]:
    """Convert a source registry entry to the generic RSS connector format."""
    configured_default = int(getattr(settings, "max_items_per_rss_source", 20))
    source_limit = int(source.get("max_items") or configured_default)
    return {
        "name": str(source.get("name") or "").strip(),
        "url": str(source.get("url") or "").strip(),
        "max_items": max(0, min(source_limit, configured_default)),
    }


def _collect_registry_rss_group(group: str, settings: Settings, logger) -> list[dict]:
    """Collect one enabled registry RSS group, continuing through failures."""
    if not bool(getattr(settings, "enable_source_registry", True)):
        logger.info("Source registry disabled; skipping group '%s'.", group)
        return []

    group_flag = {
        "financial_news": "enable_financial_news_sources",
        "cautious_publisher": "enable_cautious_publisher_sources",
        "startup_deals_optional": "enable_startup_deals_optional_sources",
    }.get(group)

    if group_flag and not bool(getattr(settings, group_flag, False)):
        logger.info("Source registry group '%s' is disabled by config.", group)
        return []

    if group == "cautious_publisher":
        logger.info("Cautious publisher sources are explicitly enabled by config.")

    include_default_disabled = group in {"cautious_publisher", "startup_deals_optional"}
    sources = get_sources_by_group(group, enabled_only=not include_default_disabled)
    if group == "financial_news":
        sources = [
            source
            for source in sources
            if str(source.get("name") or "").strip() not in DEDICATED_CONNECTOR_SOURCE_NAMES
        ]

    rss_sources = [source for source in sources if source.get("source_type") == "rss"]
    skipped_non_rss = [source for source in sources if source.get("source_type") != "rss"]
    if skipped_non_rss:
        logger.info(
            "Sources skipped because they are not direct RSS feeds in group '%s': %s",
            group,
            ", ".join(str(source.get("name")) for source in skipped_non_rss),
        )

    logger.info("Enabled %s RSS sources: %s", group, len(rss_sources))
    articles: list[dict] = []
    for source in rss_sources:
        feed = _source_to_feed(source, settings)
        if not feed["url"]:
            logger.warning("Skipping registry source with missing URL: %s", feed["name"])
            continue
        try:
            source_articles = fetch_multiple_rss_feeds(
                feeds=[feed],
                max_items_per_feed=int(feed["max_items"]),
                timeout=settings.request_timeout_seconds,
            )
        except Exception as exc:
            logger.warning("Registry RSS source failed for %s: %s", feed["name"], exc)
            source_articles = []

        logger.info(
            "Registry source '%s' collected %s articles.",
            feed["name"],
            len(source_articles),
        )
        articles.extend(source_articles)

    return articles


def _log_source_registry_status(settings: Settings, logger) -> None:
    """Log source registry counts and disabled groups for the run."""
    all_sources = get_all_sources()
    enabled_sources = [source for source in all_sources if source.get("enabled_by_default")]
    enabled_rss_sources = [source for source in enabled_sources if source.get("source_type") == "rss"]
    disabled_sources = [source for source in all_sources if not source.get("enabled_by_default")]
    cautious_disabled = [
        source for source in disabled_sources if source.get("group") == "cautious_publisher"
    ]

    logger.info("Source registry sources loaded: %s", len(all_sources))
    logger.info("Enabled source registry sources: %s", len(enabled_sources))
    logger.info("Enabled RSS sources: %s", len(enabled_rss_sources))
    logger.info(
        "Enabled central bank sources: %s",
        sum(1 for source in enabled_sources if source.get("group") == "central_bank"),
    )
    logger.info(
        "Enabled financial news sources: %s",
        sum(1 for source in enabled_sources if source.get("group") == "financial_news"),
    )
    if disabled_sources:
        logger.info(
            "Sources skipped because disabled: %s",
            ", ".join(str(source.get("name")) for source in disabled_sources),
        )
    if cautious_disabled and not bool(getattr(settings, "enable_cautious_publisher_sources", False)):
        logger.info(
            "Sources skipped because cautious publisher source is disabled: %s",
            ", ".join(str(source.get("name")) for source in cautious_disabled),
        )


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
    if settings.enable_source_registry:
        _log_source_registry_status(settings, logger)
    else:
        logger.info("Source registry is disabled.")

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

    if settings.enable_rss and settings.enable_source_registry:
        financial_news_articles = _collect_registry_rss_group(
            "financial_news",
            settings,
            logger,
        )
        macro_articles = fetch_macro_rss_sources(settings)
        cautious_publisher_articles = _collect_registry_rss_group(
            "cautious_publisher",
            settings,
            logger,
        )
        startup_deals_articles = _collect_registry_rss_group(
            "startup_deals_optional",
            settings,
            logger,
        )
        raw_articles.extend(financial_news_articles)
        raw_articles.extend(macro_articles)
        raw_articles.extend(cautious_publisher_articles)
        raw_articles.extend(startup_deals_articles)
    elif settings.enable_rss:
        logger.info("Generic RSS connector is enabled, but source registry is disabled.")
    else:
        logger.info("RSS source registry collection is disabled.")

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
