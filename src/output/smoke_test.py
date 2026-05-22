"""Smoke test for CSV, JSON, and HTML output generation."""

from __future__ import annotations

from datetime import date

from src.models import Article
from src.output.export_csv import export_articles_csv
from src.output.export_html import export_daily_brief_html
from src.output.export_json import export_articles_json


def build_fake_articles() -> list[Article]:
    """Create fake enriched articles for output testing."""
    return [
        Article(
            id="1",
            source="Test Source",
            source_type="test",
            title="Nvidia data center chips lift AI demand outlook",
            url="https://example.com/1",
            published_at="2026-05-22",
            tickers=["NVDA"],
            section="AI STOCKS",
            summary="Nvidia reported continued interest in data center chips tied to AI infrastructure demand.",
            sentiment="positive",
            risk_flags=[],
            alpha_score=80.0,
        ),
        Article(
            id="2",
            source="Test Source",
            source_type="test",
            title="Apple faces regulatory probe over app store fees",
            url="https://example.com/2",
            published_at="2026-05-22",
            tickers=["AAPL"],
            section="RISK ALERTS",
            summary="Regulators opened a probe into app store fees, adding legal and regulatory scrutiny.",
            sentiment="negative",
            risk_flags=["legal_risk", "regulatory_risk"],
            alpha_score=35.0,
        ),
    ]


def run_smoke_test() -> None:
    """Write all output formats and print their paths."""
    articles = build_fake_articles()
    run_date = date(2026, 5, 22)
    print(export_articles_csv(articles, run_date=run_date))
    print(export_articles_json(articles, run_date=run_date))
    print(export_daily_brief_html(articles, run_date=run_date))


if __name__ == "__main__":
    run_smoke_test()
