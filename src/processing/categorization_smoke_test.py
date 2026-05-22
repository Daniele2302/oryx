"""Smoke test for ticker extraction and rule-based categorization."""

from __future__ import annotations

from src.models import Article
from src.processing.categorization import categorize_article
from src.processing.ticker_extraction import enrich_tickers_and_companies


def build_fake_articles() -> list[Article]:
    """Create fake titles covering the category rules."""
    titles = [
        "Nvidia data center chips lift AI demand outlook",
        "Apple (AAPL) faces lawsuit over app store fees",
        "Microsoft announces acquisition of cloud security startup",
        "Fed holds rates as inflation and bonds remain in focus",
        "Tesla $TSLA shares rise after earnings beat",
        "Amazon warns of slower retail growth",
        "Broadcom IPO funding chatter boosts semiconductor sentiment",
        "Google parent Alphabet reports profit jumps on strong demand",
    ]

    return [
        Article(
            id=str(index),
            source="Fake Test Source",
            source_type="test",
            title=title,
            url=f"https://example.com/articles/{index}",
        )
        for index, title in enumerate(titles, start=1)
    ]


def run_smoke_test() -> None:
    """Print sections assigned to fake articles."""
    for article in build_fake_articles():
        enriched = enrich_tickers_and_companies(article)
        categorized = categorize_article(enriched)
        print(
            f"{categorized.section}: {categorized.title} "
            f"| tickers={categorized.tickers} companies={categorized.companies}"
        )


if __name__ == "__main__":
    run_smoke_test()
