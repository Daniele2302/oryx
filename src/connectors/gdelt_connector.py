"""GDELT DOC API connector for public article metadata."""

from __future__ import annotations

import logging
from typing import Any

import requests


logger = logging.getLogger("finance_news_pipeline")

GDELT_DOC_API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
DEFAULT_GDELT_FINANCE_QUERY = (
    '(finance OR markets OR stocks OR earnings OR inflation OR "central bank" '
    'OR "interest rates" OR merger OR acquisition OR startup OR funding OR '
    '"artificial intelligence" OR Nvidia OR Microsoft OR Apple)'
)


def fetch_gdelt_articles(
    query: str,
    max_records: int = 50,
    timespan: str = "1d",
    timeout: int = 15,
) -> list[dict[str, Any]]:
    """Fetch article metadata from the GDELT DOC API.

    This uses GDELT's metadata API only. It does not visit or scrape article
    pages returned by GDELT.
    """
    if not query:
        logger.warning("GDELT query is empty.")
        return []

    params = {
        "query": query,
        "mode": "ArtList",
        "format": "json",
        "maxrecords": max_records,
        "timespan": timespan,
        "sort": "HybridRel",
    }

    try:
        response = requests.get(GDELT_DOC_API_URL, params=params, timeout=timeout)
        response.raise_for_status()
    except requests.Timeout:
        logger.warning("GDELT request timed out for query: %s", query)
        return []
    except requests.ConnectionError as exc:
        logger.warning("GDELT connection error for query '%s': %s", query, exc)
        return []
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else "unknown"
        logger.warning("GDELT HTTP error %s for query '%s'.", status, query)
        return []
    except requests.RequestException as exc:
        logger.warning("GDELT request failed for query '%s': %s", query, exc)
        return []

    try:
        payload = response.json()
    except ValueError as exc:
        logger.warning("GDELT returned invalid JSON for query '%s': %s", query, exc)
        return []

    raw_articles = payload.get("articles", [])
    if not isinstance(raw_articles, list) or not raw_articles:
        logger.warning("GDELT returned no articles for query: %s", query)
        return []

    articles: list[dict[str, Any]] = []
    for item in raw_articles[: max(0, max_records)]:
        if not isinstance(item, dict):
            continue

        domain = str(item.get("domain", "") or "").strip()
        snippet = str(item.get("snippet", "") or item.get("seendescription", "") or "").strip()
        articles.append(
            {
                "title": str(item.get("title", "") or "").strip(),
                "url": str(item.get("url", "") or "").strip(),
                "published_at": str(item.get("seendate", "") or "").strip(),
                "source": domain,
                "source_domain": domain,
                "source_type": "gdelt",
                "language": str(item.get("language", "") or "").strip(),
                "description": snippet,
                "snippet": snippet,
                "raw_text": snippet,
            }
        )

    logger.info("GDELT collected %s articles for query: %s", len(articles), query)
    return articles


def fetch_default_gdelt_finance_articles(
    max_records: int = 100,
    timeout: int = 15,
    timespan: str = "1d",
) -> list[dict[str, Any]]:
    """Fetch a default broad finance query from GDELT."""
    return fetch_gdelt_articles(
        query=DEFAULT_GDELT_FINANCE_QUERY,
        max_records=max_records,
        timespan=timespan,
        timeout=timeout,
    )
