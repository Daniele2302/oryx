"""HTML export helpers for writing a simple local news report page."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path
from typing import Iterable

from src.config import settings
from src.models import Article

SECTION_ORDER = [
    "TOP PICKS",
    "AI STOCKS",
    "DEALS",
    "ALPHA SCORE",
    "RISK ALERTS",
    "DAILY BRIEF",
]

DISCLAIMER = (
    "This prototype is for informational and research purposes only. "
    "It does not provide investment advice."
)


def export_daily_brief_html(
    articles: Iterable[Article],
    output_dir: str | Path = settings.output_dir,
    run_date: date | None = None,
) -> Path:
    """Export articles to a simple static daily brief HTML page."""
    article_list = list(articles)
    current_date = run_date or date.today()
    output_path = Path(output_dir) / f"daily_brief_{current_date.isoformat()}.html"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    html = _render_page(article_list, current_date)
    output_path.write_text(html, encoding="utf-8")
    return output_path


def _render_page(articles: list[Article], run_date: date) -> str:
    """Render a complete HTML page."""
    grouped = _group_by_section(articles)
    sections_html = "\n".join(_render_section(section, grouped[section]) for section in SECTION_ORDER)

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Finance News Daily Brief - {escape(run_date.isoformat())}</title>
  <style>
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      color: #1f2933;
      background: #f6f7f9;
      line-height: 1.5;
    }}
    header, main {{
      max-width: 980px;
      margin: 0 auto;
      padding: 24px;
    }}
    header {{
      border-bottom: 1px solid #d9dee5;
      background: #ffffff;
    }}
    h1 {{
      margin: 0 0 6px;
      font-size: 28px;
    }}
    .disclaimer {{
      margin-top: 12px;
      padding: 12px;
      background: #fff7df;
      border: 1px solid #ead79c;
      border-radius: 6px;
      font-size: 14px;
    }}
    section {{
      margin: 28px 0;
    }}
    h2 {{
      font-size: 20px;
      margin: 0 0 12px;
      border-bottom: 1px solid #d9dee5;
      padding-bottom: 6px;
    }}
    .article-card {{
      background: #ffffff;
      border: 1px solid #d9dee5;
      border-radius: 6px;
      padding: 16px;
      margin-bottom: 12px;
    }}
    .article-title {{
      margin: 0 0 8px;
      font-size: 18px;
    }}
    .meta {{
      color: #5f6b7a;
      font-size: 14px;
      margin-bottom: 10px;
    }}
    .summary {{
      margin: 10px 0;
    }}
    .fields {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 8px;
      font-size: 14px;
    }}
    .label {{
      font-weight: 700;
    }}
    a {{
      color: #175cd3;
    }}
    .empty {{
      color: #5f6b7a;
      font-style: italic;
    }}
  </style>
</head>
<body>
  <header>
    <h1>Finance News Daily Brief</h1>
    <div>{escape(run_date.isoformat())}</div>
    <div class="disclaimer">{escape(DISCLAIMER)}</div>
  </header>
  <main>
    {sections_html}
  </main>
</body>
</html>
"""


def _group_by_section(articles: list[Article]) -> dict[str, list[Article]]:
    """Group articles by known section, falling back to DAILY BRIEF."""
    grouped: dict[str, list[Article]] = defaultdict(list)
    for article in articles:
        section = (article.section or "DAILY BRIEF").upper()
        if section not in SECTION_ORDER:
            section = "DAILY BRIEF"
        grouped[section].append(article)
    return grouped


def _render_section(section: str, articles: list[Article]) -> str:
    """Render one section and its article cards."""
    if not articles:
        cards = '<p class="empty">No articles in this section.</p>'
    else:
        cards = "\n".join(_render_article_card(article) for article in articles)
    return f"<section>\n<h2>{escape(section)}</h2>\n{cards}\n</section>"


def _render_article_card(article: Article) -> str:
    """Render one article card without full article text."""
    tickers = ", ".join(article.tickers) if article.tickers else "None"
    risk_flags = ", ".join(article.risk_flags) if article.risk_flags else "None"
    score = "" if article.alpha_score is None else f"{article.alpha_score:.0f}"
    summary = article.summary or article.description or "No summary available."

    return f"""<article class="article-card">
  <h3 class="article-title">{escape(article.title)}</h3>
  <div class="meta">{escape(article.source)} | {escape(article.published_at or "No date")}</div>
  <p class="summary">{escape(summary)}</p>
  <div class="fields">
    <div><span class="label">Tickers:</span> {escape(tickers)}</div>
    <div><span class="label">Sentiment:</span> {escape(article.sentiment or "neutral")}</div>
    <div><span class="label">Risk flags:</span> {escape(risk_flags)}</div>
    <div><span class="label">Experimental news score:</span> {escape(score or "N/A")}</div>
  </div>
  <p><a href="{escape(article.url, quote=True)}" target="_blank" rel="noopener noreferrer">Original source</a></p>
</article>"""
