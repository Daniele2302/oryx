"""Tests for Article model creation."""

from __future__ import annotations

import unittest

from src.models import Article


class ArticleModelTests(unittest.TestCase):
    """Article dataclass behavior."""

    def test_article_creation_and_dict_roundtrip(self) -> None:
        article = Article(
            id="abc",
            source="Test",
            source_type="rss",
            title="Apple reports earnings",
            url="https://example.com/aapl",
            tickers=["AAPL"],
        )

        restored = Article.from_dict(article.to_dict())

        self.assertEqual(restored.id, "abc")
        self.assertEqual(restored.tickers, ["AAPL"])
        self.assertIn("Apple reports earnings", restored.minimal_text_for_ai())


if __name__ == "__main__":
    unittest.main()
