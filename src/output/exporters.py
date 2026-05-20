"""Public CSV, JSON, and HTML export utilities.

Exports intentionally exclude internal article text fields such as `raw_text`
and `clean_text`. Final outputs should contain summaries, metadata, labels,
scores, and source URLs only.
"""

from __future__ import annotations

import logging
from datetime import date
from pathlib import Path
from typing import Any, Callable

import pandas as pd


logger = logging.getLogger("finance_news_pipeline")

PUBLIC_OUTPUT_COLUMNS = [
    "date",
    "collected_at",
    "published_at",
    "source",
    "source_type",
    "title",
    "url",
    "category",
    "tickers",
    "companies",
    "summary",
    "sentiment_label",
    "sentiment_score",
    "alpha_score",
    "risk_flag",
    "risk_reason",
    "language",
    "raw_text_length",
]

LIST_FIELDS = {"tickers", "companies"}
NUMERIC_FIELDS = {"sentiment_score", "alpha_score", "raw_text_length"}
BOOLEAN_FIELDS = {"risk_flag"}


def get_public_output_columns() -> list[str]:
    """Return the stable public/export column order."""
    return PUBLIC_OUTPUT_COLUMNS.copy()


def _default_value(column: str) -> Any:
    """Return a safe default value for a public output column."""
    if column in LIST_FIELDS:
        return ""
    if column in NUMERIC_FIELDS:
        return 0.0
    if column in BOOLEAN_FIELDS:
        return False
    return ""


def _format_list_cell(value: Any) -> str:
    """Convert list-like cells into comma-separated text."""
    if isinstance(value, list):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, tuple | set):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    if value is None:
        return ""
    return str(value)


def prepare_public_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Prepare a DataFrame for safe public export.

    Internal columns such as raw text, clean text, dedup keys, detailed scoring
    components, and other working fields are intentionally dropped.
    """
    public_df = df.copy(deep=True) if isinstance(df, pd.DataFrame) else pd.DataFrame()

    for column in PUBLIC_OUTPUT_COLUMNS:
        if column not in public_df.columns:
            public_df[column] = _default_value(column)

    public_df = public_df[PUBLIC_OUTPUT_COLUMNS].copy()

    for column in LIST_FIELDS:
        public_df[column] = public_df[column].apply(_format_list_cell)

    for column in NUMERIC_FIELDS:
        public_df[column] = pd.to_numeric(public_df[column], errors="coerce").fillna(0.0)

    for column in BOOLEAN_FIELDS:
        public_df[column] = public_df[column].fillna(False).astype(bool)

    return public_df


def ensure_exports_dir(exports_dir: Path) -> None:
    """Create the exports directory if it does not exist."""
    exports_dir.mkdir(parents=True, exist_ok=True)


def build_daily_export_paths(exports_dir: Path, run_date: str | None = None) -> dict[str, Path]:
    """Build daily CSV, JSON, and HTML export paths."""
    export_date = run_date or date.today().isoformat()
    return {
        "csv": exports_dir / f"{export_date}_finance_news.csv",
        "json": exports_dir / f"{export_date}_finance_news.json",
        "html": exports_dir / f"{export_date}_finance_news.html",
    }


def export_to_csv(df: pd.DataFrame, path: Path) -> Path:
    """Export a public DataFrame to UTF-8 CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8")
    logger.info("CSV exported to: %s", path)
    return path


def export_to_json(df: pd.DataFrame, path: Path) -> Path:
    """Export a public DataFrame to JSON records."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_json(path, orient="records", indent=2, force_ascii=False)
    logger.info("JSON exported to: %s", path)
    return path


def export_all_outputs(
    df: pd.DataFrame,
    settings: Any,
    html_builder: Callable[[pd.DataFrame, Path], str] | None = None,
) -> dict[str, str]:
    """Export CSV, JSON, and HTML outputs, returning string paths."""
    from src.output.html_report import build_html_report

    exports_dir = Path(getattr(settings, "exports_dir", Path("data") / "exports"))
    ensure_exports_dir(exports_dir)
    paths = build_daily_export_paths(exports_dir)
    public_df = prepare_public_dataframe(df)
    exported_paths: dict[str, str] = {}

    try:
        exported_paths["csv"] = str(export_to_csv(public_df, paths["csv"]))
    except Exception as exc:
        logger.error("CSV export failed: %s", exc)

    try:
        exported_paths["json"] = str(export_to_json(public_df, paths["json"]))
    except Exception as exc:
        logger.error("JSON export failed: %s", exc)

    try:
        builder = html_builder or build_html_report
        builder(public_df, paths["html"])
        exported_paths["html"] = str(paths["html"])
        logger.info("HTML exported to: %s", paths["html"])
    except Exception as exc:
        logger.error("HTML export failed: %s", exc)

    return exported_paths
