from src.nlp.sentiment import analyze_article_sentiment


def test_sentiment_keywords_and_bounds():
    positive = analyze_article_sentiment({"title": "Apple beats expectations and raises guidance"})
    negative = analyze_article_sentiment({"title": "Company cuts guidance after missed earnings"})
    neutral = analyze_article_sentiment({"title": "Federal Reserve publishes meeting minutes"})

    assert positive["sentiment_label"] == "positive"
    assert positive["sentiment_score"] > 0
    assert negative["sentiment_label"] == "negative"
    assert negative["sentiment_score"] < 0
    assert neutral["sentiment_label"] == "neutral"

    for article in [positive, negative, neutral]:
        assert -1.0 <= article["sentiment_score"] <= 1.0


def test_risk_flag_modestly_reduces_sentiment_score():
    base = analyze_article_sentiment({"title": "Company reports growth"})
    risky = analyze_article_sentiment({"title": "Company reports growth", "risk_flag": True})

    assert risky["sentiment_score"] < base["sentiment_score"]
