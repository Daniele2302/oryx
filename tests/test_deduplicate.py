"""Tests for article deduplication."""

from __future__ import annotations

import unittest

from src.models import Article
from src.processing.deduplicate import deduplicate_articles


class DeduplicationTests(unittest.TestCase):
    """URL-first and title-based deduplication."""

    def test_deduplicates_by_url_then_title(self) -> None:
        articles = [
            Article(id="1", source="Test", source_type="rss", title="Same Title", url="https://example.com/a?utm=1"),
            Article(id="2", source="Test", source_type="rss", title="Different Title", url="https://example.com/a?utm=2"),
            Article(id="3", source="Test", source_type="rss", title="Same Title!", url="https://example.com/b"),
        ]

        unique = deduplicate_articles(articles)

        self.assertEqual(len(unique), 1)
        self.assertEqual(unique[0].id, "1")


if __name__ == "__main__":
    unittest.main()
