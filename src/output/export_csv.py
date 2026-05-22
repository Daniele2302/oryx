"""CSV export helpers for writing normalized and enriched article outputs."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Iterable

import pandas as pd

from src.config import settings
from src.models import Article


def export_articles_csv(
    articles: Iterable[Article],
    output_dir: str | Path = settings.output_dir,
    run_date: date | None = None,
) -> Path:
    """Export articles to a dated CSV file and return the output path."""
    output_path = _output_path(output_dir, run_date)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame([article.to_dict() for article in articles]).to_csv(output_path, index=False)
    return output_path


def _output_path(output_dir: str | Path, run_date: date | None = None) -> Path:
    """Build the dated CSV output path."""
    current_date = run_date or date.today()
    return Path(output_dir) / f"articles_{current_date.isoformat()}.csv"
