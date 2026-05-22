"""Ticker extraction helpers for identifying likely public company symbols from article text."""

from __future__ import annotations

import re
from dataclasses import replace

from src.models import Article
from src.processing.clean_text import normalize_whitespace

COMPANY_TO_TICKER = {
    "Apple": "AAPL",
    "Microsoft": "MSFT",
    "Nvidia": "NVDA",
    "Tesla": "TSLA",
    "Amazon": "AMZN",
    "Meta": "META",
    "Alphabet": "GOOGL",
    "Google": "GOOGL",
    "AMD": "AMD",
    "Intel": "INTC",
    "Broadcom": "AVGO",
}

TICKER_PATTERN = re.compile(r"(?:\$|\()([A-Z]{1,5})(?:\))?")


def enrich_tickers_and_companies(article: Article) -> Article:
    """Return a copy of an article enriched with rule-based tickers and companies."""
    text = _article_text(article)
    extracted_tickers = extract_tickers(text)
    extracted_companies = extract_companies(text)

    for company in extracted_companies:
        ticker = COMPANY_TO_TICKER.get(company)
        if ticker:
            extracted_tickers.append(ticker)

    return replace(
        article,
        tickers=_dedupe([*article.tickers, *extracted_tickers], uppercase=True),
        companies=_dedupe([*article.companies, *extracted_companies]),
    )


def extract_tickers(text: str) -> list[str]:
    """Extract ticker symbols from patterns like (AAPL) and $AAPL."""
    tickers: list[str] = []
    for match in TICKER_PATTERN.finditer(text):
        ticker = match.group(1).upper()
        if ticker in set(COMPANY_TO_TICKER.values()):
            tickers.append(ticker)
    return _dedupe(tickers, uppercase=True)


def extract_companies(text: str) -> list[str]:
    """Extract known company names from article text."""
    companies: list[str] = []
    for company in COMPANY_TO_TICKER:
        pattern = re.compile(rf"\b{re.escape(company)}\b", flags=re.IGNORECASE)
        if pattern.search(text):
            companies.append(company)
    return _dedupe(companies)


def _article_text(article: Article) -> str:
    """Return compact searchable text from article metadata."""
    return normalize_whitespace(
        " ".join(
            value
            for value in (
                article.title,
                article.description,
                article.content,
                article.summary,
            )
            if value
        )
    )


def _dedupe(values: list[str], uppercase: bool = False) -> list[str]:
    """Return non-empty unique values while preserving order."""
    seen: set[str] = set()
    unique_values: list[str] = []
    for value in values:
        normalized = normalize_whitespace(value)
        if uppercase:
            normalized = normalized.upper()
        key = normalized.casefold()
        if normalized and key not in seen:
            seen.add(key)
            unique_values.append(normalized)
    return unique_values
