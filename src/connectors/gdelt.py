"""GDELT connector for accessing public global news metadata."""

from __future__ import annotations

import argparse
import json
import logging
from typing import Any

import requests

from src.connectors.base import BaseConnector
from src.models import Article
from src.utils.hashing import sha256_text

logger = logging.getLogger("finance_news_pipeline")


class GDELTConnector(BaseConnector):
    """Connector for GDELT DOC API article metadata."""

    API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
    DEFAULT_QUERY = '(stock market OR earnings OR "central bank" OR inflation OR finance)'

    def __init__(
        self,
        query_terms: str | None = None,
        max_records: int = 10,
        english_only: bool = True,
    ) -> None:
        super().__init__(source_name="GDELT", source_type="api")
        self.query_terms = query_terms or self.DEFAULT_QUERY
        self.max_records = max(1, min(max_records, 250))
        self.english_only = english_only

    def fetch(self) -> list[Article]:
        """Fetch GDELT DOC API metadata and normalize valid articles."""
        query = self.query_terms
        if self.english_only and "sourcelang:" not in query.lower():
            query = f"({query}) sourcelang:english"

        params = {
            "query": query,
            "mode": "ArtList",
            "format": "json",
            "maxrecords": self.max_records,
            "sort": "HybridRel",
        }

        try:
            response = requests.get(
                self.API_URL,
                params=params,
                headers={"User-Agent": "finance-news-pipeline/0.1"},
                timeout=20,
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            logger.warning("GDELT fetch failed: %s", exc)
            return []

        articles = []
        for item in payload.get("articles", []):
            article = self.normalize_item(item)
            if article is not None:
                articles.append(article)

        logger.info("Fetched %s articles from GDELT", len(articles))
        return articles

    def normalize_item(self, item: dict[str, Any]) -> Article | None:
        """Convert one GDELT article record into the standard Article schema."""
        title = _clean_string(item.get("title"))
        url = _clean_string(item.get("url"))
        if not title or not url:
            logger.debug("Skipping GDELT item without title or URL")
            return None

        source = _clean_string(item.get("domain")) or self.source_name
        published_at = _clean_string(item.get("seendate"))
        language = _clean_string(item.get("language"))

        article = Article(
            id="",
            source=source,
            source_type=self.source_type,
            title=title,
            url=url,
            published_at=published_at,
            language=language,
            description=_clean_string(item.get("snippet")),
            section=_clean_string(item.get("sourcecountry")),
        )
        article.id = sha256_text(article.stable_identity_text())
        return article


def _clean_string(value: Any) -> str | None:
    """Return a compact string or None."""
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def fetch_and_print(query_terms: str | None = None, max_records: int = 3) -> None:
    """Fetch a small GDELT sample and print normalized articles."""
    articles = GDELTConnector(query_terms=query_terms, max_records=max_records).fetch()
    print(json.dumps([article.to_dict() for article in articles], indent=2, ensure_ascii=False))


def main() -> None:
    """Run a small GDELT connector smoke test."""
    parser = argparse.ArgumentParser(description="Fetch GDELT finance metadata.")
    parser.add_argument("--query", default=None, help="GDELT DOC API query terms.")
    parser.add_argument("--max-records", type=int, default=3, help="Maximum records to fetch.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
    fetch_and_print(query_terms=args.query, max_records=args.max_records)


if __name__ == "__main__":
    main()
