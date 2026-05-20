from src.nlp.categorization import categorize_article
from src.nlp.risk_detection import detect_article_risk


def test_expected_category_assignments():
    assert (
        categorize_article(
            {"title": "Nvidia launches generative AI GPU", "tickers": ["NVDA"], "companies": ["Nvidia"]}
        )["category"]
        == "AI STOCKS"
    )
    assert categorize_article({"title": "Startup announces Series B funding round"})["category"] == "DEALS"
    assert categorize_article({"title": "Federal Reserve holds interest rates steady"})["category"] == "DAILY BRIEF"
    assert (
        categorize_article(
            {"title": "Apple earnings beat estimates and raises guidance", "tickers": ["AAPL"], "companies": ["Apple"]}
        )["category"]
        == "ALPHA SCORE"
    )


def test_risk_detection_and_risk_alert_category():
    risky = detect_article_risk({"title": "Company faces SEC probe and fraud investigation"})

    assert risky["risk_flag"] is True
    assert risky["risk_reason"]
    assert categorize_article(risky)["category"] == "RISK ALERTS"
