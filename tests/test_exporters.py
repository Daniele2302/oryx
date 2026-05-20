import json

import pandas as pd

from src.output.exporters import export_to_csv, export_to_json, prepare_public_dataframe
from src.output.html_report import build_html_report


def _sample_df():
    return pd.DataFrame(
        [
            {
                "title": "Apple earnings",
                "source": "Test Source",
                "category": "ALPHA SCORE",
                "summary": "Apple reported revenue growth.",
                "url": "https://example.com/apple",
                "tickers": ["AAPL"],
                "companies": ["Apple"],
                "sentiment_label": "positive",
                "sentiment_score": 0.5,
                "alpha_score": 82,
                "risk_flag": False,
                "risk_reason": "",
                "raw_text": "FULL INTERNAL TEXT",
                "clean_text": "CLEAN INTERNAL TEXT",
            }
        ]
    )


def test_prepare_public_dataframe_removes_internal_columns():
    public_df = prepare_public_dataframe(_sample_df())

    assert "raw_text" not in public_df.columns
    assert "clean_text" not in public_df.columns
    assert "summary" in public_df.columns
    assert "url" in public_df.columns
    assert "alpha_score" in public_df.columns
    assert "risk_flag" in public_df.columns


def test_csv_json_and_html_exports(tmp_path):
    public_df = prepare_public_dataframe(_sample_df())
    csv_path = export_to_csv(public_df, tmp_path / "out.csv")
    json_path = export_to_json(public_df, tmp_path / "out.json")
    html = build_html_report(public_df, tmp_path / "out.html")

    assert csv_path.exists()
    assert json_path.exists()
    assert json.loads(json_path.read_text())
    assert "not investment advice" in html.lower()
    assert "alpha score" in html.lower()
    assert "https://example.com/apple" in html
    assert "FULL INTERNAL TEXT" not in html
    assert "CLEAN INTERNAL TEXT" not in html
