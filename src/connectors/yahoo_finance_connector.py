"""Yahoo Finance RSS connector for public feed metadata."""

from __future__ import annotations

import logging
from typing import Any

from src.connectors.rss_connector import fetch_rss_feed


logger = logging.getLogger("finance_news_pipeline")

YAHOO_FINANCE_RSS_URL = "https://finance.yahoo.com/rss/topstories"


def fetch_yahoo_finance_rss(max_items: int = 30, timeout: int = 15) -> list[dict[str, Any]]:
    """Fetch Yahoo Finance public RSS metadata without scraping web pages."""
    try:
        articles = fetch_rss_feed(
            feed_url=YAHOO_FINANCE_RSS_URL,
            source_name="Yahoo Finance",
            max_items=max_items,
            timeout=timeout,
        )
    except Exception as exc:
        logger.warning("Yahoo Finance RSS connector failed: %s", exc)
        return []

    logger.info("Yahoo Finance RSS collected %s articles.", len(articles))
    return articles
