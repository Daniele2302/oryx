"""Very simple local HTML report for public finance news outputs."""

from __future__ import annotations

import html
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd


CATEGORY_ORDER = [
    "TOP PICKS",
    "AI STOCKS",
    "DEALS",
    "ALPHA SCORE",
    "RISK ALERTS",
    "DAILY BRIEF",
]

HTML_DISCLAIMER = (
    "This report is an experimental prototype for organizing finance news. "
    "It is not investment advice. The Alpha Score is an experimental news "
    "relevance score and is not a buy, sell, or hold recommendation."
)


def escape_html(value: Any) -> str:
    """Escape source-provided values for safe HTML rendering."""
    if value is None:
        return ""
    return html.escape(str(value), quote=True)


def format_list_field(value: Any) -> str:
    """Format ticker/company list fields for display."""
    if isinstance(value, list):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    if isinstance(value, tuple | set):
        return ", ".join(str(item).strip() for item in value if str(item).strip())
    if value is None:
        return ""
    return str(value).strip()


def build_article_card(article: dict[str, Any]) -> str:
    """Build one simple article card without internal/full-text fields."""
    title = escape_html(article.get("title") or "Untitled")
    source = escape_html(article.get("source"))
    published_at = escape_html(article.get("published_at") or article.get("date"))
    category = escape_html(article.get("category") or "OTHER")
    summary = escape_html(article.get("summary"))
    tickers = escape_html(format_list_field(article.get("tickers")))
    companies = escape_html(format_list_field(article.get("companies")))
    sentiment_label = escape_html(article.get("sentiment_label"))
    sentiment_score = escape_html(article.get("sentiment_score"))
    alpha_score = escape_html(article.get("alpha_score"))
    risk_flag = bool(article.get("risk_flag"))
    risk_reason = escape_html(article.get("risk_reason"))
    url = str(article.get("url") or "").strip()
    safe_url = escape_html(url)

    risk_html = ""
    if risk_flag:
        risk_html = f"""
        <p class="risk"><strong>Risk flag:</strong> Yes<br>
        <strong>Reason:</strong> {risk_reason}</p>
        """

    link_html = (
        f'<a class="source-link" href="{safe_url}" target="_blank" rel="noopener noreferrer">'
        "Open source</a>"
        if url
        else ""
    )

    return f"""
    <article class="card">
      <h3>{title}</h3>
      <p class="meta">{source} {f"· {published_at}" if published_at else ""} · {category}</p>
      <p>{summary}</p>
      <dl>
        <dt>Tickers</dt><dd>{tickers}</dd>
        <dt>Companies</dt><dd>{companies}</dd>
        <dt>Sentiment</dt><dd>{sentiment_label} ({sentiment_score})</dd>
        <dt>Alpha Score</dt><dd>{alpha_score}</dd>
      </dl>
      {risk_html}
      {link_html}
    </article>
    """


def group_articles_by_category(df: pd.DataFrame) -> dict[str, list[dict[str, Any]]]:
    """Group article records by expected report category."""
    groups: dict[str, list[dict[str, Any]]] = {category: [] for category in CATEGORY_ORDER}
    groups["OTHER"] = []

    if not isinstance(df, pd.DataFrame) or df.empty:
        return groups

    for article in df.to_dict(orient="records"):
        category = str(article.get("category") or "OTHER").upper()
        if category not in groups:
            category = "OTHER"
        groups[category].append(article)

    return groups


def build_html_report(
    df: pd.DataFrame,
    output_path: Path | None = None,
    title: str = "Finance News Prototype - Daily Report",
) -> str:
    """Build and optionally write a complete simple HTML report."""
    groups = group_articles_by_category(df)
    generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    sections = []
    for category, articles in groups.items():
        cards = "\n".join(build_article_card(article) for article in articles)
        empty = "<p class=\"empty\">No articles in this section.</p>" if not articles else ""
        sections.append(
            f"""
            <section>
              <h2>{escape_html(category)}</h2>
              {empty}
              {cards}
            </section>
            """
        )

    html_report = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape_html(title)}</title>
  <style>
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #f5f6f8;
      color: #17202a;
      line-height: 1.5;
    }}
    .container {{
      max-width: 980px;
      margin: 0 auto;
      padding: 28px 18px 48px;
    }}
    h1 {{ margin-bottom: 4px; }}
    h2 {{
      margin-top: 34px;
      padding-bottom: 8px;
      border-bottom: 1px solid #d8dde5;
    }}
    .timestamp {{ color: #5f6b7a; margin-top: 0; }}
    .disclaimer {{
      background: #fff8df;
      border: 1px solid #ead999;
      padding: 12px 14px;
      border-radius: 6px;
      margin: 18px 0 24px;
    }}
    .card {{
      background: #ffffff;
      border: 1px solid #dfe4ea;
      border-radius: 6px;
      padding: 16px;
      margin: 12px 0;
    }}
    .card h3 {{ margin: 0 0 6px; font-size: 18px; }}
    .meta {{ color: #5f6b7a; font-size: 14px; margin-top: 0; }}
    dl {{
      display: grid;
      grid-template-columns: 120px 1fr;
      gap: 4px 10px;
      margin: 12px 0;
    }}
    dt {{ font-weight: 700; color: #344054; }}
    dd {{ margin: 0; }}
    .risk {{
      border-left: 4px solid #b42318;
      background: #fff1f0;
      padding: 8px 10px;
    }}
    .source-link {{
      display: inline-block;
      margin-top: 8px;
      color: #0b57d0;
      font-weight: 700;
    }}
    .empty {{ color: #6b7280; }}
  </style>
</head>
<body>
  <main class="container">
    <h1>{escape_html(title)}</h1>
    <p class="timestamp">Generated at {escape_html(generated_at)}</p>
    <div class="disclaimer">{escape_html(HTML_DISCLAIMER)}</div>
    {''.join(sections)}
  </main>
</body>
</html>
"""

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(html_report, encoding="utf-8")

    return html_report
