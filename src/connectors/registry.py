"""Connector registry for enabling sources without changing pipeline orchestration."""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass

from src.config import Settings
from src.connectors.base import BaseConnector
from src.connectors.gdelt import GDELTConnector
from src.connectors.rss_generic import GenericRSSConnector
from src.connectors.sec_edgar import SECEdgarConnector
from src.connectors.yahoo_finance_rss import YahooFinanceRSSConnector

ConnectorFactory = Callable[[Settings], BaseConnector]


@dataclass(frozen=True)
class SourceDefinition:
    """Metadata for one source in the connector registry."""

    source_id: str
    display_name: str
    enabled_by_default: bool = False
    implemented: bool = False
    source_type: str = "placeholder"
    notes: str = ""
    factory: ConnectorFactory | None = None

    @property
    def available(self) -> bool:
        """Return whether the source has an implemented connector factory."""
        return self.implemented and self.factory is not None


def list_source_definitions() -> list[SourceDefinition]:
    """Return all known source definitions, including disabled placeholders."""
    return [
        SourceDefinition(
            source_id="yahoo_finance",
            display_name="Yahoo Finance",
            enabled_by_default=True,
            implemented=True,
            source_type="rss",
            notes="Public Yahoo Finance RSS metadata.",
            factory=lambda settings: YahooFinanceRSSConnector(
                max_articles=settings.max_articles_per_source
            ),
        ),
        SourceDefinition(
            source_id="gdelt",
            display_name="GDELT",
            enabled_by_default=True,
            implemented=True,
            source_type="api",
            notes="Public GDELT DOC API metadata.",
            factory=lambda settings: GDELTConnector(
                max_records=min(settings.max_articles_per_source, 20)
            ),
        ),
        *_public_rss_sources(),
        SourceDefinition(
            source_id="sec_edgar",
            display_name="SEC EDGAR",
            enabled_by_default=True,
            implemented=True,
            source_type="api",
            notes="Official SEC company submissions metadata.",
            factory=lambda settings: SECEdgarConnector(
                ciks=["0000320193"],
                max_filings_per_company=settings.max_articles_per_source,
                user_agent=settings.sec_user_agent,
            ),
        ),
        *_placeholder_sources(),
    ]


def get_source_definition(source_id: str) -> SourceDefinition | None:
    """Return a source definition by ID."""
    normalized_id = source_id.strip().casefold()
    for definition in list_source_definitions():
        if definition.source_id.casefold() == normalized_id:
            return definition
    return None


def build_enabled_connectors(
    settings: Settings,
    logger: logging.Logger | None = None,
) -> list[BaseConnector]:
    """Instantiate enabled and implemented connectors from settings."""
    registry = {definition.source_id: definition for definition in list_source_definitions()}
    connectors: list[BaseConnector] = []

    for source_id in settings.enabled_sources:
        definition = registry.get(source_id)
        if definition is None:
            if logger:
                logger.warning("Configured source '%s' is not in the registry", source_id)
            continue

        if not definition.available:
            if logger:
                logger.info(
                    "Source %s is registered but disabled/unavailable: %s",
                    definition.display_name,
                    definition.notes or "No connector implemented yet.",
                )
            continue

        try:
            connectors.append(definition.factory(settings))
        except Exception as exc:
            if logger:
                logger.warning("Could not initialize source %s: %s", definition.display_name, exc)

    return connectors


def _placeholder_sources() -> list[SourceDefinition]:
    """Return documented future sources that are unavailable until legally configured."""
    implemented_source_ids = {
        "yahoo_finance",
        "gdelt",
        "sec_edgar",
        *{source.source_id for source in _public_rss_sources()},
    }
    implemented_aliases = {
        "The New York Times",
        "MarketWatch",
        "CNBC Markets",
        "Investing.com",
        "Fortune Finance",
        "Business Insider Markets",
        "TechCrunch Startup News",
        "PE Hub",
        "Sifted",
        "StrictlyVC",
        "VentureBeat",
        "Tech.eu",
        "EU-Startups",
        "Y Combinator News",
        "Project Syndicate",
        "IMF News",
        "World Bank News",
        "Federal Reserve News",
        "ECB Newsroom",
        "BIS - Bank for International Settlements",
        "OECD Economy News",
        "ZeroHedge",
        "CoinDesk Markets",
        "The Block (Crypto Finance)",
    }
    names = [
        "Sole24Ore",
        "Milano Finanza MF",
        "The New York Times",
        "The Economist",
        "Bloomberg",
        "Bloomberg Business",
        "Reuters Markets",
        "Financial Times",
        "The Wall Street Journal",
        "Barron's",
        "CNBC Pro",
        "MarketWatch",
        "Investing.com",
        "Seeking Alpha",
        "Mergermarket",
        "PitchBook",
        "PE Hub",
        "Private Equity International",
        "Buyouts Insider",
        "Crunchbase News",
        "Axios Pro Rata",
        "Sifted",
        "TechCrunch Startup News",
        "The Information",
        "ZeroHedge",
        "Institutional Investor",
        "Hedgeweek",
        "Risk.net",
        "AlphaSense Insights",
        "Real Vision",
        "Macro Hive",
        "Topdown Charts",
        "The Bear Traps Report",
        "BCA Research",
        "TradingView News",
        "Finviz",
        "Benzinga Pro",
        "The Kobeissi Letter",
        "Unusual Whales",
        "Stocktwits",
        "Investopedia Markets News",
        "Investor's Business Daily (IBD)",
        "Morningstar",
        "Zacks Investment Research",
        "StrictlyVC",
        "Dealroom",
        "VentureBeat",
        "CB Insights",
        "SaaStr",
        "Crunchbase",
        "Tech.eu",
        "EU-Startups",
        "Y Combinator News",
        "a16z Future",
        "Project Syndicate",
        "IMF News",
        "World Bank News",
        "Federal Reserve News",
        "ECB Newsroom",
        "BIS - Bank for International Settlements",
        "OECD Economy News",
        "Semafor Business",
        "Puck News Finance",
        "Breakingviews by Reuters",
        "DealBook NYT",
        "Fortune Finance",
        "Business Insider Markets",
        "Nikkei Asia Markets",
        "South China Morning Post Business",
        "Financial News London",
        "Citywire",
        "The Block (Crypto Finance)",
        "CoinDesk Markets",
    ]

    return [
        SourceDefinition(
            source_id=_source_id_from_name(name),
            display_name=name,
            enabled_by_default=False,
            implemented=False,
            source_type="placeholder",
            notes=(
                "Documented for future use. Disabled until a legal public feed, "
                "licensed API, official API, or user-provided API key is configured."
            ),
        )
        for name in names
        if _source_id_from_name(name) not in implemented_source_ids
        and name not in implemented_aliases
    ]


def _public_rss_sources() -> list[SourceDefinition]:
    """Return implemented public or official RSS metadata sources."""
    rss_sources = [
        (
            "marketwatch",
            "MarketWatch",
            "https://feeds.marketwatch.com/marketwatch/topstories/",
            "Public MarketWatch top stories RSS metadata.",
        ),
        (
            "nyt_business",
            "The New York Times Business",
            "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
            "Public NYT Business RSS metadata. Articles may require subscription; no full text is fetched.",
        ),
        (
            "cnbc_markets",
            "CNBC Markets",
            "https://www.cnbc.com/id/10000664/device/rss/rss.html",
            "Public CNBC markets RSS metadata. CNBC Pro remains disabled.",
        ),
        (
            "investing_news",
            "Investing.com",
            "https://www.investing.com/rss/news.rss",
            "Public Investing.com RSS metadata. No page scraping or trading signals are ingested.",
        ),
        (
            "fortune_finance",
            "Fortune Finance",
            "https://fortune.com/section/finance/feed/",
            "Public Fortune Finance RSS metadata.",
        ),
        (
            "business_insider_markets",
            "Business Insider Markets",
            "https://www.businessinsider.com/markets/rss",
            "Public Business Insider Markets RSS metadata where available.",
        ),
        (
            "techcrunch_startups",
            "TechCrunch Startup News",
            "https://techcrunch.com/category/startups/feed/",
            "Public TechCrunch startups RSS metadata.",
        ),
        (
            "pe_hub",
            "PE Hub",
            "https://www.pehub.com/feed/",
            "Public PE Hub RSS metadata.",
        ),
        (
            "sifted",
            "Sifted",
            "https://sifted.eu/feed",
            "Public Sifted RSS metadata where available.",
        ),
        (
            "strictlyvc",
            "StrictlyVC",
            "https://strictlyvc.com/feed/",
            "Public StrictlyVC RSS metadata.",
        ),
        (
            "venturebeat",
            "VentureBeat",
            "https://venturebeat.com/feed/",
            "Public VentureBeat RSS metadata.",
        ),
        (
            "tech_eu",
            "Tech.eu",
            "https://tech.eu/feed/",
            "Public Tech.eu RSS metadata.",
        ),
        (
            "eu_startups",
            "EU-Startups",
            "https://www.eu-startups.com/feed/",
            "Public EU-Startups RSS metadata.",
        ),
        (
            "yc_news",
            "Y Combinator News",
            "https://www.ycombinator.com/blog/rss",
            "Official Y Combinator blog RSS metadata.",
        ),
        (
            "project_syndicate",
            "Project Syndicate",
            "https://www.project-syndicate.org/rss",
            "Public Project Syndicate RSS metadata. Full articles may be licensed/paywalled.",
        ),
        (
            "imf_news",
            "IMF News",
            "https://www.imf.org/en/News/rss",
            "Official IMF news RSS metadata.",
        ),
        (
            "world_bank_news",
            "World Bank News",
            "https://www.worldbank.org/en/news/all?format=rss",
            "Official World Bank news RSS metadata where available.",
        ),
        (
            "federal_reserve_news",
            "Federal Reserve News",
            "https://www.federalreserve.gov/feeds/press_all.xml",
            "Official Federal Reserve press release RSS metadata.",
        ),
        (
            "ecb_newsroom",
            "ECB Newsroom",
            "https://www.ecb.europa.eu/rss/press.html",
            "Official ECB press RSS metadata.",
        ),
        (
            "bis",
            "BIS - Bank for International Settlements",
            "https://www.bis.org/doclist/all_pressrels.rss",
            "Official BIS press release RSS metadata.",
        ),
        (
            "oecd_news",
            "OECD Economy News",
            "https://www.oecd.org/newsroom/publicationsdocuments/rss.xml",
            "Official OECD newsroom RSS metadata where available.",
        ),
        (
            "zerohedge",
            "ZeroHedge",
            "https://feeds.feedburner.com/zerohedge/feed",
            "Public ZeroHedge RSS metadata.",
        ),
        (
            "coindesk_markets",
            "CoinDesk Markets",
            "https://www.coindesk.com/arc/outboundfeeds/rss/",
            "Public CoinDesk RSS metadata.",
        ),
        (
            "the_block_crypto",
            "The Block - Crypto Finance",
            "https://www.theblock.co/rss.xml",
            "Public The Block RSS metadata where available.",
        ),
    ]

    return [
        SourceDefinition(
            source_id=source_id,
            display_name=display_name,
            enabled_by_default=True,
            implemented=True,
            source_type="rss",
            notes=notes,
            factory=lambda settings, name=display_name, url=feed_url: GenericRSSConnector(
                source_name=name,
                feed_url=url,
                max_articles=settings.max_articles_per_source,
            ),
        )
        for source_id, display_name, feed_url, notes in rss_sources
    ]


def _source_id_from_name(name: str) -> str:
    """Convert a display name into a stable source ID."""
    keep_chars = [char.lower() if char.isalnum() else "_" for char in name]
    source_id = "".join(keep_chars)
    while "__" in source_id:
        source_id = source_id.replace("__", "_")
    return source_id.strip("_")
