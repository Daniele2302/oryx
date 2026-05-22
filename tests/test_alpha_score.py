"""Tests for experimental news scoring."""

from __future__ import annotations

import unittest

from src.models import Article
from src.scoring.alpha_score import calculate_alpha_score


class AlphaScoreTests(unittest.TestCase):
    """Experimental score formula checks."""

    def test_calculates_expected_score(self) -> None:
        article = Article(
            id="1",
            source="Test",
            source_type="rss",
            title="Nvidia AI demand rises",
            url="https://example.com/nvda",
            section="AI STOCKS",
            sentiment="positive",
            tickers=["NVDA"],
            risk_flags=["valuation_risk"],
        )

        self.assertEqual(calculate_alpha_score(article), 75.0)


if __name__ == "__main__":
    unittest.main()
