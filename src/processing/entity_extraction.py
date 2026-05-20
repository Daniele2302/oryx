"""Simple ticker and company extraction utilities."""

from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

import pandas as pd


logger = logging.getLogger("finance_news_pipeline")

DEFAULT_TICKER_REFERENCE_PATH = Path(__file__).resolve().parents[2] / "data" / "reference" / "tickers.csv"
COMMON_FALSE_POSITIVES = {"CEO", "CFO", "IPO", "ETF", "EPS", "GDP", "SEC", "USA", "AI"}


def load_ticker_reference(path: str | Path | None = None) -> pd.DataFrame:
    """Load the local ticker reference file, returning an empty DataFrame if missing."""
    reference_path = Path(path) if path else DEFAULT_TICKER_REFERENCE_PATH
    if not reference_path.exists():
        logger.warning("Ticker reference file missing: %s", reference_path)
        return pd.DataFrame(columns=["ticker", "company_name", "exchange", "sector"])

    try:
        ticker_df = pd.read_csv(reference_path)
    except Exception as exc:
        logger.warning("Could not load ticker reference file %s: %s", reference_path, exc)
        return pd.DataFrame(columns=["ticker", "company_name", "exchange", "sector"])

    expected = {"ticker", "company_name"}
    if not expected.issubset(ticker_df.columns):
        logger.warning("Ticker reference file missing expected columns: %s", reference_path)
        return pd.DataFrame(columns=["ticker", "company_name", "exchange", "sector"])

    ticker_df["ticker"] = ticker_df["ticker"].astype(str).str.upper().str.strip()
    ticker_df["company_name"] = ticker_df["company_name"].astype(str).str.strip()
    return ticker_df


def _ordered_unique(values: list[str]) -> list[str]:
    """Return values with duplicates removed while preserving order."""
    seen: set[str] = set()
    unique: list[str] = []
    for value in values:
        text = str(value).strip()
        key = text.upper()
        if text and key not in seen:
            seen.add(key)
            unique.append(text)
    return unique


def extract_tickers_from_text(text: str | None, ticker_df: pd.DataFrame) -> list[str]:
    """Extract ticker symbols from explicit symbols and known company names."""
    if text is None or ticker_df.empty:
        return []

    value = str(text)
    found: list[str] = []
    valid_tickers = set(ticker_df["ticker"].dropna().astype(str).str.upper())

    for match in re.findall(r"\$([A-Z]{1,5})(?![A-Z])", value):
        ticker = match.upper()
        if ticker in valid_tickers and ticker not in COMMON_FALSE_POSITIVES:
            found.append(ticker)

    exchange_pattern = r"\b(?:NASDAQ|NYSE|AMEX):\s*([A-Z]{1,5})\b"
    for match in re.findall(exchange_pattern, value, flags=re.IGNORECASE):
        ticker = match.upper()
        if ticker in valid_tickers and ticker not in COMMON_FALSE_POSITIVES:
            found.append(ticker)

    for _, row in ticker_df.iterrows():
        ticker = str(row.get("ticker", "")).upper().strip()
        company = str(row.get("company_name", "")).strip()
        if not ticker or not company:
            continue
        pattern = rf"\b{re.escape(company)}\b"
        if re.search(pattern, value, flags=re.IGNORECASE):
            found.append(ticker)

    return _ordered_unique(found)


def extract_companies_from_text(text: str | None, ticker_df: pd.DataFrame) -> list[str]:
    """Extract known company names from text using the ticker reference."""
    if text is None or ticker_df.empty:
        return []

    value = str(text)
    companies: list[str] = []
    for _, row in ticker_df.iterrows():
        company = str(row.get("company_name", "")).strip()
        if not company:
            continue
        pattern = rf"\b{re.escape(company)}\b"
        if re.search(pattern, value, flags=re.IGNORECASE):
            companies.append(company)

    return _ordered_unique(companies)


def enrich_article_entities(article: dict[str, Any], ticker_df: pd.DataFrame) -> dict[str, Any]:
    """Extract and merge tickers/companies for one article."""
    if not isinstance(article, dict):
        return {}

    text = " ".join(
        str(article.get(field) or "")
        for field in ["title", "description", "clean_text"]
        if article.get(field)
    )
    existing_tickers = article.get("tickers") if isinstance(article.get("tickers"), list) else []
    existing_companies = article.get("companies") if isinstance(article.get("companies"), list) else []

    article["tickers"] = _ordered_unique(
        [str(ticker).upper() for ticker in existing_tickers]
        + extract_tickers_from_text(text, ticker_df)
    )
    article["companies"] = _ordered_unique(
        [str(company) for company in existing_companies]
        + extract_companies_from_text(text, ticker_df)
    )
    return article


def enrich_articles_entities(
    articles: list[dict[str, Any]],
    ticker_reference_path: str | Path | None = None,
) -> list[dict[str, Any]]:
    """Enrich a list of articles with first-pass ticker and company matches."""
    ticker_df = load_ticker_reference(ticker_reference_path)
    enriched_articles: list[dict[str, Any]] = []

    for article in articles or []:
        try:
            enriched = enrich_article_entities(article, ticker_df)
            if enriched:
                enriched_articles.append(enriched)
        except Exception as exc:
            logger.warning("Skipping article after entity extraction error: %s", exc)

    with_tickers = sum(1 for article in enriched_articles if article.get("tickers"))
    with_companies = sum(1 for article in enriched_articles if article.get("companies"))
    logger.info(
        "Entity extraction enriched %s articles with tickers and %s with companies.",
        with_tickers,
        with_companies,
    )
    return enriched_articles
