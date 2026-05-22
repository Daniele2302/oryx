"""Smoke tests for the experimental scoring layer."""

from __future__ import annotations

from src.models import Article
from src.scoring.alpha_score import calculate_alpha_score


def build_fake_articles() -> list[tuple[Article, float]]:
    """Create fake articles with expected Experimental News Scores."""
    return [
        (
            Article(
                id="1",
                source="Test",
                source_type="test",
                title="Nvidia AI chip demand rises",
                url="https://example.com/1",
                section="AI STOCKS",
                sentiment="positive",
                tickers=["NVDA"],
            ),
            80.0,
        ),
        (
            Article(
                id="2",
                source="Test",
                source_type="test",
                title="Company faces lawsuit and probe",
                url="https://example.com/2",
                section="RISK ALERTS",
                sentiment="negative",
                risk_flags=["legal_risk", "regulatory_risk"],
                companies=["Example Co"],
            ),
            35.0,
        ),
        (
            Article(
                id="3",
                source="Test",
                source_type="test",
                title="Fed rates update",
                url="https://example.com/3",
                section="DAILY BRIEF",
                sentiment="mixed",
            ),
            50.0,
        ),
        (
            Article(
                id="4",
                source="Test",
                source_type="test",
                title="Deal announced",
                url="https://example.com/4",
                section="DEALS",
                sentiment="neutral",
                risk_flags=[
                    "legal_risk",
                    "regulatory_risk",
                    "debt_risk",
                    "macro_risk",
                    "liquidity_risk",
                    "valuation_risk",
                ],
                tickers=["ABC"],
            ),
            40.0,
        ),
    ]


def run_smoke_test() -> None:
    """Run simple score assertions and print results."""
    for article, expected_score in build_fake_articles():
        score = calculate_alpha_score(article)
        assert score == expected_score, (article.title, score, expected_score)
        print(f"{score:.0f}: {article.title}")


if __name__ == "__main__":
    run_smoke_test()
