"""Central registry of conservative public finance and macro sources.

This module stores source definitions only. Collection code should use official
RSS/API/public-feed endpoints, preserve source URLs, and review each source's
official terms before production or commercial use.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any


REQUIRED_SOURCE_FIELDS = {
    "name",
    "group",
    "source_type",
    "url",
    "enabled_by_default",
    "language",
    "region",
    "legal_note",
    "max_items",
}

VALID_SOURCE_GROUPS = {
    "financial_news",
    "central_bank",
    "international_institution",
    "cautious_publisher",
    "startup_deals_optional",
}

# URLs are official publisher pages or RSS/API/public-feed endpoints. Feeds that
# need account access, extra terms review, or endpoint confirmation stay disabled
# by default.
SOURCES: list[dict[str, Any]] = [
    {
        "name": "Yahoo Finance",
        "group": "financial_news",
        "source_type": "rss",
        "url": "https://finance.yahoo.com/rss/topstories",
        "enabled_by_default": True,
        "language": "en",
        "region": "Global/US",
        "legal_note": "Use RSS metadata/snippets/link only. Do not scrape full articles.",
        "max_items": 20,
        "category_hint": "markets",
        "priority": 90,
    },
    {
        "name": "NPR Business / Economy",
        "group": "financial_news",
        "source_type": "rss",
        "url": "https://feeds.npr.org/1017/rss.xml",
        "enabled_by_default": True,
        "language": "en",
        "region": "US",
        "legal_note": (
            "Use public RSS metadata/snippets/link only. Validate feed availability "
            "from the user's location and review terms before production."
        ),
        "max_items": 20,
        "category_hint": "economy",
        "priority": 70,
        "notes": "NPR RSS access and topic IDs may vary; validate locally before relying on it.",
    },
    {
        "name": "Marketplace",
        "group": "financial_news",
        "source_type": "rss",
        "url": "https://www.marketplace.org/feed/",
        "enabled_by_default": False,
        "language": "en",
        "region": "US",
        "legal_note": "Public business/economy feed. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "economy",
        "priority": 65,
        "notes": "Returned HTTP 403 during live validation; verify official feed access before enabling.",
    },
    {
        "name": "Nasdaq Trader Trade Halts",
        "group": "financial_news",
        "source_type": "rss",
        "url": "https://www.nasdaqtrader.com/rss.aspx?feed=currenttradinghalts",
        "enabled_by_default": False,
        "language": "en",
        "region": "US",
        "legal_note": "Use official RSS metadata/snippets/link only. Review Nasdaq terms before production.",
        "max_items": 20,
        "category_hint": "markets",
        "priority": 60,
        "notes": "Returned malformed RSS during live validation; verify official RSS endpoint before enabling.",
    },
    {
        "name": "Federal Reserve",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.federalreserve.gov/feeds/press_all.xml",
        "enabled_by_default": True,
        "language": "en",
        "region": "US",
        "legal_note": "Official public feed. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 100,
    },
    {
        "name": "European Central Bank",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.ecb.europa.eu/rss/press.html",
        "enabled_by_default": True,
        "language": "en",
        "region": "Euro Area",
        "legal_note": (
            "Official ECB RSS page includes press releases, speeches, publications, "
            "and exchange rates. Use metadata/snippets/link only."
        ),
        "max_items": 20,
        "category_hint": "macro",
        "priority": 100,
    },
    {
        "name": "Bank of England",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.bankofengland.co.uk/rss/news",
        "enabled_by_default": True,
        "language": "en",
        "region": "UK",
        "legal_note": "Official Bank of England RSS page. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 95,
    },
    {
        "name": "Bank of Japan",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.boj.or.jp/rss/whatsnew.xml",
        "enabled_by_default": True,
        "language": "en",
        "region": "Japan",
        "legal_note": "Official BOJ RSS/What's New feed. Use metadata/title/link only and filter English if available.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 85,
        "notes": "Feed may include Japanese-language updates; downstream language filtering is required.",
    },
    {
        "name": "Bank of Canada",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.bankofcanada.ca/content_type/press-releases/feed/",
        "enabled_by_default": True,
        "language": "en",
        "region": "Canada",
        "legal_note": "Official Bank of Canada RSS feeds. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 85,
    },
    {
        "name": "Swiss National Bank",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.snb.ch/en/news-publications/media-releases/rss",
        "enabled_by_default": False,
        "language": "en",
        "region": "Switzerland",
        "legal_note": "Official SNB RSS/calendar feeds or media release RSS. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 80,
        "notes": "Returned HTTP 404 during live validation; verify official RSS endpoint before enabling.",
    },
    {
        "name": "Reserve Bank of Australia",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.rba.gov.au/rss/rss-cb-media-releases.xml",
        "enabled_by_default": False,
        "language": "en",
        "region": "Australia",
        "legal_note": "Official RBA RSS feeds. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 80,
        "notes": "Returned HTTP 403 during live validation; verify official RSS access before enabling.",
    },
    {
        "name": "Norges Bank",
        "group": "central_bank",
        "source_type": "rss",
        "url": "https://www.norges-bank.no/en/rss-feeds/press-releases/",
        "enabled_by_default": False,
        "language": "en",
        "region": "Norway",
        "legal_note": "Official Norges Bank RSS feeds. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 80,
        "notes": "Returned HTTP 404 during live validation; verify official RSS endpoint before enabling.",
    },
    {
        "name": "Monetary Authority of Singapore",
        "group": "central_bank",
        "source_type": "public_news_page_or_updates",
        "url": "https://www.mas.gov.sg/news",
        "enabled_by_default": False,
        "language": "en",
        "region": "Singapore",
        "legal_note": (
            "Official MAS news/updates page. Enable only if a stable RSS/feed/API endpoint "
            "is confirmed. Do not scrape aggressively."
        ),
        "max_items": 20,
        "notes": "Verify official RSS/API endpoint before enabling.",
    },
    {
        "name": "Bank for International Settlements",
        "group": "international_institution",
        "source_type": "rss",
        "url": "https://www.bis.org/list/all/index.rss",
        "enabled_by_default": False,
        "language": "en",
        "region": "Global",
        "legal_note": "Official BIS RSS feeds. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 90,
        "notes": "Returned HTTP 404 during live validation; verify official RSS endpoint before enabling.",
    },
    {
        "name": "International Monetary Fund",
        "group": "international_institution",
        "source_type": "rss_or_public_news",
        "url": "https://www.imf.org/en/news/rss",
        "enabled_by_default": False,
        "language": "en",
        "region": "Global",
        "legal_note": "Use official IMF RSS/news feeds only. Review terms before production.",
        "max_items": 20,
        "notes": "Verify stable official RSS endpoint before enabling automated collection.",
    },
    {
        "name": "World Bank",
        "group": "international_institution",
        "source_type": "public_api_or_rss",
        "url": "https://www.worldbank.org/en/news",
        "enabled_by_default": False,
        "language": "en",
        "region": "Global",
        "legal_note": "Use official World Bank public news API/RSS only. Review terms before production.",
        "max_items": 20,
        "notes": "Verify stable public news API/feed before enabling.",
    },
    {
        "name": "Asian Development Bank",
        "group": "international_institution",
        "source_type": "rss",
        "url": "https://www.adb.org/rss/news-releases",
        "enabled_by_default": False,
        "language": "en",
        "region": "Asia-Pacific",
        "legal_note": "Official RSS feed. Use metadata/snippets/link only.",
        "max_items": 20,
        "category_hint": "macro",
        "priority": 70,
        "notes": "Returned HTTP 403 during live validation; verify official RSS access before enabling.",
    },
    {
        "name": "Financial Times myFT RSS",
        "group": "cautious_publisher",
        "source_type": "rss",
        "url": "https://www.ft.com/myft/following",
        "enabled_by_default": False,
        "language": "en",
        "region": "Global/UK",
        "legal_note": (
            "Use only legally accessible myFT RSS metadata/snippets/links associated "
            "with the user's account or public FT news feed pages. Do not bypass "
            "paywalls. Do not scrape full articles. Do not export full text. Review "
            "FT terms before any production/commercial use."
        ),
        "max_items": 20,
        "requires_account": True,
        "notes": "Provide a confirmed account-specific RSS URL before enabling.",
    },
    {
        "name": "Le Monde English Economy",
        "group": "cautious_publisher",
        "source_type": "rss",
        "url": "https://www.lemonde.fr/en/economy/rss_full.xml",
        "enabled_by_default": False,
        "language": "en",
        "region": "Europe/France",
        "legal_note": (
            "Use only if terms permit the intended use. Many publisher RSS feeds are "
            "for personal/non-commercial use only. Review official terms before production."
        ),
        "max_items": 20,
        "notes": "Verify official RSS endpoint and permitted use before enabling.",
    },
    {
        "name": "TechCrunch Startups",
        "group": "startup_deals_optional",
        "source_type": "rss",
        "url": "https://techcrunch.com/category/startups/feed/",
        "enabled_by_default": False,
        "language": "en",
        "region": "Global/US",
        "legal_note": "Use RSS metadata/snippets/link only. Review terms before production.",
        "max_items": 20,
        "category_hint": "deals",
    },
    {
        "name": "Crunchbase News",
        "group": "startup_deals_optional",
        "source_type": "rss",
        "url": "https://news.crunchbase.com/feed/",
        "enabled_by_default": False,
        "language": "en",
        "region": "Global/US",
        "legal_note": "Use RSS metadata/snippets/link only. Review terms before production.",
        "max_items": 20,
        "category_hint": "deals",
    },
    {
        "name": "EU-Startups",
        "group": "startup_deals_optional",
        "source_type": "rss",
        "url": "https://www.eu-startups.com/feed/",
        "enabled_by_default": False,
        "language": "en",
        "region": "Europe",
        "legal_note": "Use RSS metadata/snippets/link only. Review terms before production.",
        "max_items": 20,
        "category_hint": "deals",
    },
]


def validate_source_definition(source: dict[str, Any]) -> bool:
    """Return whether a source contains the required registry fields."""
    if not isinstance(source, dict):
        return False
    if not REQUIRED_SOURCE_FIELDS.issubset(source):
        return False
    if source.get("group") not in VALID_SOURCE_GROUPS:
        return False
    if not isinstance(source.get("enabled_by_default"), bool):
        return False
    if not str(source.get("name") or "").strip():
        return False
    if not str(source.get("url") or "").strip():
        return False
    if not str(source.get("legal_note") or "").strip():
        return False
    try:
        return int(source.get("max_items", 0)) > 0
    except (TypeError, ValueError):
        return False


def get_all_sources() -> list[dict[str, Any]]:
    """Return all registered sources as defensive copies."""
    return deepcopy(SOURCES)


def get_enabled_sources(include_disabled: bool = False) -> list[dict[str, Any]]:
    """Return enabled-by-default sources, or all sources when requested."""
    sources = get_all_sources()
    if include_disabled:
        return sources
    return [source for source in sources if bool(source.get("enabled_by_default"))]


def get_sources_by_group(group: str, enabled_only: bool = True) -> list[dict[str, Any]]:
    """Return sources for one registry group."""
    sources = get_enabled_sources(include_disabled=not enabled_only)
    return [source for source in sources if source.get("group") == group]


def get_rss_sources(enabled_only: bool = True) -> list[dict[str, Any]]:
    """Return sources that are configured as direct RSS feeds."""
    sources = get_enabled_sources(include_disabled=not enabled_only)
    return [source for source in sources if source.get("source_type") == "rss"]
