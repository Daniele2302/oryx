"""Smoke test for cached OpenAI enrichment behavior."""

from __future__ import annotations

from src.models import Article
from src.nlp.openai_client import enrich_article


def run_smoke_test() -> None:
    """Run enrichment on a fake article and print the structured result."""
    article = Article(
        id="nlp-smoke-test",
        source="Fake Test Source",
        source_type="test",
        title="Nvidia shares move after data center chip demand update",
        url="https://example.com/nlp-smoke-test",
        description="The company discussed demand trends for AI infrastructure.",
        tickers=["NVDA"],
        companies=["Nvidia"],
        topics=["AI STOCKS"],
    )
    print(enrich_article(article))


if __name__ == "__main__":
    run_smoke_test()
