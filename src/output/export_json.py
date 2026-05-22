"""JSON export helpers for writing structured article and enrichment outputs."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from typing import Iterable

from src.config import settings
from src.models import Article


def export_articles_json(
    articles: Iterable[Article],
    output_dir: str | Path = settings.output_dir,
    run_date: date | None = None,
) -> Path:
    """Export articles to a dated JSON file and return the output path."""
    output_path = _output_path(output_dir, run_date)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8") as file:
        json.dump([article.to_dict() for article in articles], file, ensure_ascii=False, indent=2)

    return output_path


def _output_path(output_dir: str | Path, run_date: date | None = None) -> Path:
    """Build the dated JSON output path."""
    current_date = run_date or date.today()
    return Path(output_dir) / f"articles_{current_date.isoformat()}.json"
