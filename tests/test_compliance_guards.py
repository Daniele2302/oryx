from pathlib import Path

import pandas as pd

from src.connectors.source_registry import get_all_sources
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


def test_source_registry_legal_notes_are_not_empty():
    assert all(str(source.get("legal_note") or "").strip() for source in get_all_sources())


def test_cautious_publisher_sources_are_disabled_by_default():
    cautious_sources = [
        source for source in get_all_sources() if source.get("group") == "cautious_publisher"
    ]

    assert cautious_sources
    assert all(not source.get("enabled_by_default") for source in cautious_sources)


def test_connector_modules_do_not_import_selenium_or_browser_automation():
    connector_dir = Path("src/connectors")
    combined = "\n".join(path.read_text().lower() for path in connector_dir.glob("*.py"))
    forbidden_terms = [
        "selenium",
        "undetected_chromedriver",
        "webdriver",
        "playwright",
        "browser automation",
    ]

    assert all(term not in combined for term in forbidden_terms)


def test_connectors_do_not_contain_paywall_circumvention_logic():
    connector_dir = Path("src/connectors")
    implementation_files = [
        path for path in connector_dir.glob("*.py") if path.name != "source_registry.py"
    ]
    combined = "\n".join(path.read_text().lower() for path in implementation_files)
    forbidden_phrases = [
        "bypass paywall",
        "circumvent paywall",
        "disable robots",
        "ignore robots",
        "copy full article",
        "full article scraper",
    ]

    assert all(phrase not in combined for phrase in forbidden_phrases)


def test_readme_states_output_policy_and_provider_terms_review():
    readme = Path("README.md").read_text().lower()

    assert "summaries, metadata" in readme
    assert "source urls" in readme or "source url" in readme
    assert "full article text" in readme
    assert "terms of service" in readme
    assert "docs/legal_compliance_checklist.md" in readme
    assert "no paywall bypassing" in readme
