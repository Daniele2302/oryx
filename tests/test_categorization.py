"""Tests for ticker extraction and categorization."""

from __future__ import annotations

import unittest

from src.models import Article
from src.processing.categorization import categorize_article
from src.processing.ticker_extraction import enrich_tickers_and_companies


class CategorizationTests(unittest.TestCase):
    """Rule-based article categorization."""

    def test_ai_stock_category_and_ticker_extraction(self) -> None:
        article = Article(
            id="1",
            source="Test",
            source_type="rss",
            title="Nvidia (NVDA) chips power AI data centers",
            url="https://example.com/nvda",
        )

        enriched = enrich_tickers_and_companies(article)
        categorized = categorize_article(enriched)

        self.assertEqual(categorized.section, "AI STOCKS")
        self.assertIn("NVDA", categorized.tickers)
        self.assertIn("Nvidia", categorized.companies)


if __name__ == "__main__":
    unittest.main()
