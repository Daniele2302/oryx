"""Yahoo Finance RSS connector for public finance news feed ingestion."""

from __future__ import annotations

import argparse
import json
import logging

from src.connectors.rss_generic import GenericRSSConnector
from src.models import Article

logger = logging.getLogger("finance_news_pipeline")


class YahooFinanceRSSConnector(GenericRSSConnector):
    """Connector for Yahoo Finance public RSS metadata."""

    DEFAULT_FEED_URL = "https://finance.yahoo.com/news/rssindex"

    def __init__(self, feed_url: str = DEFAULT_FEED_URL, max_articles: int | None = None) -> None:
        super().__init__(source_name="Yahoo Finance", feed_url=feed_url)
        self.max_articles = max_articles

    def fetch(self) -> list[Article]:
        """Fetch Yahoo Finance RSS metadata with an optional local result limit."""
        articles = super().fetch()
        if self.max_articles is None:
            return articles
        return articles[: self.max_articles]


def fetch_and_print(limit: int = 3) -> None:
    """Fetch Yahoo Finance RSS metadata and print a small normalized sample."""
    articles = YahooFinanceRSSConnector(max_articles=limit).fetch()
    print(json.dumps([article.to_dict() for article in articles], indent=2, ensure_ascii=False))


def main() -> None:
    """Run a small Yahoo Finance RSS connector smoke test."""
    parser = argparse.ArgumentParser(description="Fetch Yahoo Finance RSS metadata.")
    parser.add_argument("--limit", type=int, default=3, help="Number of normalized articles to print.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
    fetch_and_print(limit=args.limit)


if __name__ == "__main__":
    main()
