from src.processing.normalization import (
    articles_to_dataframe,
    empty_article,
    get_article_schema,
    normalize_raw_article,
)


def test_schema_and_empty_article_are_complete():
    schema = get_article_schema()
    article = empty_article()

    assert "article_id" in schema
    assert "raw_text" in schema
    assert set(article.keys()) == set(schema)


def test_normalize_raw_article_rss_api_and_gdelt_inputs():
    rss = normalize_raw_article(
        {
            "title": "Fed update",
            "link": "https://example.com/feed?utm_source=rss#frag",
            "summary": "Central bank update.",
            "published": "Wed, 20 May 2026 08:30:00 GMT",
            "source": "RSS Source",
        },
        source_type="rss",
    )
    api = normalize_raw_article(
        {
            "headline": "Apple earnings beat",
            "url": "https://example.com/aapl",
            "datetime": 1789816200,
            "symbols": ["AAPL"],
            "company_names": ["Apple"],
            "snippet": "Apple reported revenue growth.",
        },
        source_type="finance_api",
    )
    gdelt = normalize_raw_article(
        {
            "title": "Markets rise",
            "url": "https://gdelt.example/article",
            "seendate": "20260520T101500Z",
            "domain": "gdelt.example",
        },
        source_type="gdelt",
    )
    missing = normalize_raw_article({})

    for article in [rss, api, gdelt, missing]:
        assert article["article_id"]
        assert "dedup_key" in article
        assert isinstance(article["raw_text_length"], int)

    assert rss["url"] == "https://example.com/feed"
    assert api["tickers"] == ["AAPL"]
    assert gdelt["source"] == "gdelt.example"


def test_articles_to_dataframe_has_expected_columns():
    article = normalize_raw_article({"title": "Test", "url": "https://example.com"})
    df = articles_to_dataframe([article])

    assert list(df.columns) == get_article_schema()
    assert len(df) == 1
