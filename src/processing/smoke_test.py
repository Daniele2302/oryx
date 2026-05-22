"""Smoke tests for the article processing layer."""

from __future__ import annotations

from src.models import Article
from src.processing.deduplicate import deduplicate_articles
from src.processing.language_filter import filter_english_articles
from src.processing.normalize import normalize_articles
from src.utils.logging_utils import configure_logging


def build_fake_articles() -> list[Article]:
    """Create fake articles with duplicates and messy text."""
    return [
        Article(
            id="",
            source="Yahoo Finance",
            source_type="rss",
            title="  Company shares rise after earnings beat  ",
            url="https://example.com/news/earnings?utm_source=test",
            description="<p>Revenue rose faster than expected.</p>",
            tickers=[" exm ", "EXM"],
        ),
        Article(
            id="duplicate-url",
            source="Yahoo Finance",
            source_type="rss",
            title="Company shares rise after earnings beat",
            url="https://example.com/news/earnings?utm_campaign=duplicate",
            description="Revenue rose faster than expected.",
        ),
        Article(
            id="duplicate-title",
            source="GDELT",
            source_type="api",
            title="Company shares rise after earnings beat!",
            url="https://another.example.com/story",
            description="Analysts lifted forecasts after the report.",
        ),
        Article(
            id="spanish",
            source="Example Spanish Feed",
            source_type="rss",
            title="Las acciones suben tras resultados sólidos",
            url="https://example.es/noticias/resultados",
            description="La compañía informó ingresos mejores de lo esperado.",
        ),
    ]


def run_smoke_test() -> None:
    """Run a small processing test and print resulting counts."""
    configure_logging(log_level="INFO")
    articles = build_fake_articles()
    normalized = normalize_articles(articles)
    english = filter_english_articles(normalized)
    unique = deduplicate_articles(english)

    print(f"input: {len(articles)}")
    print(f"normalized: {len(normalized)}")
    print(f"english: {len(english)}")
    print(f"unique: {len(unique)}")
    for article in unique:
        print(article.to_dict())


if __name__ == "__main__":
    run_smoke_test()
