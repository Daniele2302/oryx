"""Normalize raw finance news records into the canonical article schema."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import pandas as pd


ARTICLE_SCHEMA = [
    "article_id",
    "date",
    "collected_at",
    "published_at",
    "source",
    "source_type",
    "title",
    "url",
    "language",
    "raw_text",
    "raw_text_length",
    "clean_text",
    "summary",
    "category",
    "tickers",
    "companies",
    "sentiment_label",
    "sentiment_score",
    "risk_flag",
    "risk_reason",
    "alpha_score",
    "dedup_key",
    "description",
    "author",
    "image_url",
    "provider_category",
    "source_domain",
]

LIST_FIELDS = {"tickers", "companies"}
BOOL_FIELDS = {"risk_flag"}
NUMERIC_FIELDS = {"sentiment_score", "alpha_score"}
INTEGER_FIELDS = {"raw_text_length"}
DATE_FIELDS = {"date", "collected_at", "published_at"}

TRACKING_QUERY_PREFIXES = ("utm_",)
TRACKING_QUERY_KEYS = {"fbclid", "gclid", "mc_cid", "mc_eid"}


def get_article_schema() -> list[str]:
    """Return the canonical article column names in stable order."""
    return ARTICLE_SCHEMA.copy()


def empty_article() -> dict[str, Any]:
    """Return a canonical article dictionary populated with safe defaults."""
    article: dict[str, Any] = {}
    for field in ARTICLE_SCHEMA:
        if field in LIST_FIELDS:
            article[field] = []
        elif field in BOOL_FIELDS:
            article[field] = False
        elif field in NUMERIC_FIELDS:
            article[field] = 0.0
        elif field in INTEGER_FIELDS:
            article[field] = 0
        else:
            article[field] = ""
    return article


def normalize_url(url: str | None) -> str:
    """Return a lightly cleaned URL string.

    This intentionally avoids aggressive canonicalization. It trims whitespace,
    removes fragments, and drops obvious tracking query parameters.
    """
    if url is None:
        return ""

    clean_url = str(url).strip()
    if not clean_url:
        return ""

    try:
        parts = urlsplit(clean_url)
    except ValueError:
        return clean_url

    query_items = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        key_lower = key.lower()
        if key_lower in TRACKING_QUERY_KEYS:
            continue
        if key_lower.startswith(TRACKING_QUERY_PREFIXES):
            continue
        query_items.append((key, value))

    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(query_items, doseq=True),
            "",
        )
    )


def normalize_title(title: str | None) -> str:
    """Return a stripped title with repeated whitespace collapsed."""
    if title is None:
        return ""
    return re.sub(r"\s+", " ", str(title)).strip()


def parse_datetime(value: Any) -> str:
    """Parse common date values into an ISO-like UTC string when possible."""
    if value is None or value == "":
        return ""

    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, (int, float)):
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp = timestamp / 1000
        try:
            parsed = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        except (OverflowError, OSError, ValueError):
            return ""
    else:
        text = str(value).strip()
        if not text:
            return ""
        try:
            parsed_timestamp = pd.to_datetime(text, utc=True, errors="coerce")
        except (TypeError, ValueError, OverflowError):
            return ""
        if pd.isna(parsed_timestamp):
            return ""
        parsed = parsed_timestamp.to_pydatetime()

    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    else:
        parsed = parsed.astimezone(timezone.utc)

    return parsed.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def generate_article_id(url: str, title: str, published_at: str) -> str:
    """Generate a short stable article ID from URL or title/date fallback."""
    basis = normalize_url(url) or f"{normalize_title(title).lower()}|{published_at}"
    digest = hashlib.sha256(basis.encode("utf-8")).hexdigest()
    return digest[:16]


def create_dedup_key(title: str, url: str) -> str:
    """Create a stable key useful for later deduplication passes."""
    clean_url = normalize_url(url)
    if clean_url:
        return clean_url.lower()
    return normalize_title(title).lower()


def _first_non_empty(raw: dict[str, Any], keys: list[str]) -> Any:
    """Return the first non-empty value from a dictionary for several keys."""
    for key in keys:
        value = raw.get(key)
        if value is None:
            continue
        if isinstance(value, str) and value.strip() == "":
            continue
        if isinstance(value, list) and not value:
            continue
        return value
    return ""


def _safe_string(value: Any) -> str:
    """Convert values to strings while treating missing values as blank."""
    if value is None:
        return ""
    return str(value).strip()


def _safe_list(value: Any) -> list[str]:
    """Convert common list-like values into a clean list of strings."""
    if value is None or value == "":
        return []
    if isinstance(value, list):
        items = value
    elif isinstance(value, (tuple, set)):
        items = list(value)
    else:
        items = [value]

    clean_items = []
    for item in items:
        if isinstance(item, dict):
            item = item.get("symbol") or item.get("ticker") or item.get("name") or ""
        text = _safe_string(item)
        if text:
            clean_items.append(text)
    return clean_items


def _source_domain_from_url(url: str) -> str:
    """Extract a lowercase source domain from a normalized URL."""
    if not url:
        return ""
    try:
        return urlsplit(url).netloc.lower()
    except ValueError:
        return ""


def normalize_raw_article(
    raw: dict[str, Any] | None,
    source_type: str = "",
    default_source: str = "",
) -> dict[str, Any]:
    """Normalize one raw article dictionary into the canonical schema.

    The mapper accepts common key variants from RSS, market data APIs, GDELT-like
    records, and similar sources. Missing or malformed values fall back to safe
    defaults so downstream modules can rely on every canonical field existing.
    """
    if not isinstance(raw, dict):
        raw = {}

    article = empty_article()

    title = normalize_title(_first_non_empty(raw, ["title", "headline", "name"]))
    url = normalize_url(_first_non_empty(raw, ["url", "link", "article_url"]))
    published_at = parse_datetime(
        _first_non_empty(raw, ["published_at", "published", "pubDate", "datetime", "seendate"])
    )
    collected_at = (
        datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    )

    source = _safe_string(_first_non_empty(raw, ["source", "publisher", "domain"]))
    if not source:
        source = _safe_string(default_source)

    raw_text = _safe_string(
        _first_non_empty(raw, ["raw_text", "text", "content", "description", "summary", "snippet"])
    )
    description = _safe_string(_first_non_empty(raw, ["description", "summary", "snippet"]))

    language = _safe_string(_first_non_empty(raw, ["language", "lang"]))
    tickers = _safe_list(_first_non_empty(raw, ["tickers", "symbols", "entities"]))
    companies = _safe_list(_first_non_empty(raw, ["companies", "company_names"]))

    article.update(
        {
            "article_id": generate_article_id(url, title, published_at),
            "date": published_at[:10] if published_at else "",
            "collected_at": collected_at,
            "published_at": published_at,
            "source": source,
            "source_type": _safe_string(source_type)
            or _safe_string(_first_non_empty(raw, ["source_type"])),
            "title": title,
            "url": url,
            "language": language,
            "raw_text": raw_text,
            "raw_text_length": len(raw_text),
            "tickers": tickers,
            "companies": companies,
            "dedup_key": create_dedup_key(title, url),
            "description": description,
            "author": _safe_string(_first_non_empty(raw, ["author", "byline", "creator"])),
            "image_url": normalize_url(_first_non_empty(raw, ["image_url", "image", "thumbnail"])),
            "provider_category": _safe_string(
                _first_non_empty(raw, ["provider_category", "category", "section"])
            ),
            "source_domain": _safe_string(_first_non_empty(raw, ["source_domain", "domain"]))
            or _source_domain_from_url(url),
        }
    )

    return article


def normalize_articles(
    raw_articles: list[dict[str, Any]] | None,
    source_type: str = "",
    default_source: str = "",
) -> list[dict[str, Any]]:
    """Normalize a list of raw article dictionaries."""
    if not raw_articles:
        return []

    return [
        normalize_raw_article(raw, source_type=source_type, default_source=default_source)
        for raw in raw_articles
    ]


def articles_to_dataframe(articles: list[dict[str, Any]] | None) -> pd.DataFrame:
    """Return normalized articles as a DataFrame with canonical column order."""
    schema = get_article_schema()
    if not articles:
        return pd.DataFrame(columns=schema)

    normalized_rows = []
    for article in articles:
        row = empty_article()
        if isinstance(article, dict):
            for key in schema:
                if key in article:
                    row[key] = article[key]
        normalized_rows.append(row)

    return pd.DataFrame(normalized_rows, columns=schema)
