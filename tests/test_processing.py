from src.processing.cleaning import clean_article, clean_text
from src.processing.deduplication import deduplicate_articles
from src.processing.entity_extraction import (
    extract_companies_from_text,
    extract_tickers_from_text,
    load_ticker_reference,
)
from src.processing.language_filter import detect_article_language


def test_cleaning_removes_html_and_populates_clean_text():
    assert clean_text("<p>Apple &amp; Nvidia</p> Read more") == "Apple & Nvidia"
    article = clean_article({"title": "Fallback", "description": "<b>Microsoft wins</b>"})

    assert article["clean_text"] == "Microsoft wins"


def test_deduplication_removes_duplicate_urls_and_titles():
    rows = [
        {"url": "https://x.com/a", "title": "Apple earnings rise", "clean_text": "long"},
        {"url": "https://x.com/a", "title": "Apple earnings rise", "clean_text": "short"},
        {"url": "https://x.com/b", "title": "Apple earnings rise!", "clean_text": "other"},
        {"url": "https://x.com/c", "title": "Nvidia shares jump", "clean_text": "other"},
    ]

    deduped = deduplicate_articles(rows)

    assert len(deduped) == 2


def test_entity_extraction_detects_tickers_and_companies():
    ticker_df = load_ticker_reference()
    text = "Apple and Nvidia rallied. $AAPL rose while NASDAQ: NVDA gained."

    tickers = extract_tickers_from_text(text, ticker_df)
    companies = extract_companies_from_text(text, ticker_df)

    assert "AAPL" in tickers
    assert "NVDA" in tickers
    assert "Apple" in companies
    assert "Nvidia" in companies


def test_language_detection_handles_short_or_missing_text_safely():
    assert detect_article_language({}) == ""
    assert detect_article_language({"title": "Update"}) == ""
