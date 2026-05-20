from src.scoring.alpha_score import (
    ALPHA_SCORE_DISCLAIMER,
    compute_article_alpha_score,
    sort_articles_for_output,
)


def _sample_article(**overrides):
    article = {
        "title": "Nvidia earnings beat estimates on generative AI GPU demand",
        "summary": "Nvidia reported revenue growth and raises guidance.",
        "url": "https://example.com/nvda",
        "source": "Yahoo Finance",
        "source_type": "rss",
        "category": "AI STOCKS",
        "tickers": ["NVDA"],
        "companies": ["Nvidia"],
        "sentiment_score": 0.5,
        "risk_flag": False,
        "published_at": "2026-05-20T10:00:00Z",
    }
    article.update(overrides)
    return article


def test_alpha_score_components_and_disclaimer():
    scored = compute_article_alpha_score(_sample_article())
    no_entity = compute_article_alpha_score(_sample_article(tickers=[], companies=[]))
    risky = compute_article_alpha_score(
        _sample_article(risk_flag=True, risk_reason="Legal/regulatory risk: investigation, SEC probe")
    )
    negative = compute_article_alpha_score(_sample_article(sentiment_score=-1.0))

    assert 0 <= scored["alpha_score"] <= 100
    assert scored["alpha_score"] > no_entity["alpha_score"]
    assert risky["alpha_score"] < scored["alpha_score"]
    assert scored["alpha_score"] > negative["alpha_score"]
    assert "Not investment advice" in ALPHA_SCORE_DISCLAIMER
    assert "Not a buy/sell/hold recommendation" in ALPHA_SCORE_DISCLAIMER


def test_sort_articles_for_output_limits_and_sorts():
    low = compute_article_alpha_score(_sample_article(title="Minor update", sentiment_score=-1.0))
    high = compute_article_alpha_score(_sample_article())

    sorted_rows = sort_articles_for_output([low, high], limit=1)

    assert len(sorted_rows) == 1
    assert sorted_rows[0]["alpha_score"] >= low["alpha_score"]
