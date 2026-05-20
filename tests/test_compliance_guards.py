from pathlib import Path

import pandas as pd

from src.output.exporters import PUBLIC_OUTPUT_COLUMNS, prepare_public_dataframe
from src.output.html_report import build_html_report


def test_public_columns_exclude_internal_full_text_fields():
    forbidden = {
        "raw_text",
        "clean_text",
        "full_text",
        "article_body",
        "body",
        "content",
        "dedup_key",
        "category_scores",
        "alpha_score_components",
    }

    assert forbidden.isdisjoint(PUBLIC_OUTPUT_COLUMNS)


def test_public_dataframe_and_html_do_not_expose_internal_text():
    df = pd.DataFrame(
        [
            {
                "title": "Test",
                "summary": "Brief summary",
                "url": "https://example.com",
                "raw_text": "DO NOT EXPORT RAW",
                "clean_text": "DO NOT EXPORT CLEAN",
                "category": "TOP PICKS",
                "alpha_score": 70,
            }
        ]
    )
    public_df = prepare_public_dataframe(df)
    html = build_html_report(public_df)

    assert "raw_text" not in public_df.columns
    assert "clean_text" not in public_df.columns
    assert "DO NOT EXPORT RAW" not in html
    assert "DO NOT EXPORT CLEAN" not in html
    assert "not investment advice" in html.lower()
    assert "alpha score" in html.lower()


def test_connector_modules_do_not_contain_obvious_paywall_bypass_language():
    connector_dir = Path("src/connectors")
    combined = "\n".join(path.read_text().lower() for path in connector_dir.glob("*.py"))
    forbidden_terms = [
        "bypass",
        "circumvent",
        "paywall",
        "selenium",
        "undetected_chromedriver",
        "scraper to copy full article",
    ]

    assert all(term not in combined for term in forbidden_terms)


def test_readme_states_output_policy_and_provider_terms_review():
    readme = Path("README.md").read_text().lower()

    assert "summaries, metadata" in readme
    assert "source urls" in readme or "source url" in readme
    assert "full article text" in readme
    assert "terms of service" in readme
    assert "docs/legal_compliance_checklist.md" in readme
