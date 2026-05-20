"""Macro feed connector for official central-bank and institution RSS sources."""

from __future__ import annotations

import logging
from typing import Any

from src.connectors.rss_connector import fetch_multiple_rss_feeds
from src.connectors.source_registry import get_all_sources, get_rss_sources


logger = logging.getLogger("finance_news_pipeline")

MACRO_SOURCE_GROUPS = {"central_bank", "international_institution"}


def _source_max_items(source: dict[str, Any], settings: Any) -> int:
    """Resolve a conservative per-source item limit."""
    configured_default = int(getattr(settings, "max_items_per_rss_source", 20))
    source_limit = int(source.get("max_items") or configured_default)
    return max(0, min(source_limit, configured_default))


def _rss_feed_dict(source: dict[str, Any], settings: Any) -> dict[str, Any]:
    """Convert a registry source into the generic RSS connector shape."""
    return {
        "name": str(source.get("name") or "").strip(),
        "url": str(source.get("url") or "").strip(),
        "max_items": _source_max_items(source, settings),
    }


def _enabled_macro_sources(settings: Any) -> list[dict[str, Any]]:
    """Return registry RSS sources enabled for macro collection."""
    if not bool(getattr(settings, "enable_source_registry", True)):
        logger.info("Source registry is disabled for macro feeds.")
        return []

    enabled_groups: set[str] = set()
    if bool(getattr(settings, "enable_central_bank_sources", True)):
        enabled_groups.add("central_bank")
    if bool(getattr(settings, "enable_international_institution_sources", True)):
        enabled_groups.add("international_institution")

    rss_sources = get_rss_sources(enabled_only=True)
    enabled_macro_groups = MACRO_SOURCE_GROUPS & enabled_groups
    macro_sources = [source for source in rss_sources if source.get("group") in enabled_macro_groups]
    logger.info(
        "Enabled central bank sources: %s",
        sum(1 for source in macro_sources if source.get("group") == "central_bank"),
    )
    logger.info(
        "Enabled international institution sources: %s",
        sum(1 for s in macro_sources if s.get("group") == "international_institution"),
    )
    return macro_sources


def fetch_macro_rss_sources(settings: Any) -> list[dict[str, Any]]:
    """Fetch enabled central-bank and international-institution RSS sources."""
    all_sources = get_all_sources()
    macro_sources = _enabled_macro_sources(settings)
    disabled_macro_sources = [
        source
        for source in all_sources
        if source.get("group") in MACRO_SOURCE_GROUPS and not source.get("enabled_by_default")
    ]

    logger.info("Source registry sources loaded: %s", len(all_sources))
    logger.info("Enabled macro RSS sources: %s", len(macro_sources))
    if disabled_macro_sources:
        logger.info(
            "Macro sources skipped because disabled: %s",
            ", ".join(str(source.get("name")) for source in disabled_macro_sources),
        )

    articles: list[dict[str, Any]] = []
    timeout = int(getattr(settings, "request_timeout_seconds", 15))

    for source in macro_sources:
        feed = _rss_feed_dict(source, settings)
        if not feed["url"]:
            logger.warning("Skipping macro source with missing URL: %s", feed["name"])
            continue
        try:
            source_articles = fetch_multiple_rss_feeds(
                feeds=[feed],
                max_items_per_feed=feed["max_items"],
                timeout=timeout,
            )
        except Exception as exc:
            logger.warning("Macro RSS source failed for %s: %s", feed["name"], exc)
            source_articles = []

        logger.info("Macro source '%s' collected %s articles.", feed["name"], len(source_articles))
        articles.extend(source_articles)

    return articles
