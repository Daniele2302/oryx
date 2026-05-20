"""Transparent rule-based risk detection for finance news articles."""

from __future__ import annotations

import logging
import re
from typing import Any


logger = logging.getLogger("finance_news_pipeline")

RISK_KEYWORD_GROUPS = {
    "LEGAL_REGULATORY": [
        "lawsuit",
        "investigation",
        "sec probe",
        "probe",
        "subpoena",
        "antitrust",
        "settlement",
        "fine",
        "penalty",
        "charges",
        "civil complaint",
    ],
    "FINANCIAL_DISTRESS": [
        "bankruptcy",
        "default",
        "liquidity concern",
        "insolvency",
        "restructuring",
        "debt restructuring",
        "covenant breach",
        "going concern",
    ],
    "ACCOUNTING_GOVERNANCE": [
        "fraud",
        "accounting issue",
        "restatement",
        "short seller report",
        "short seller",
    ],
    "OPERATING_RISK": [
        "layoffs",
        "recall",
        "data breach",
        "cyberattack",
        "sanctions",
    ],
    "MARKET_EARNINGS_RISK": [
        "downgrade",
        "profit warning",
        "missed earnings",
        "guidance cut",
    ],
}

RISK_GROUP_LABELS = {
    "LEGAL_REGULATORY": "Legal/regulatory risk",
    "FINANCIAL_DISTRESS": "Financial distress risk",
    "ACCOUNTING_GOVERNANCE": "Accounting/governance risk",
    "OPERATING_RISK": "Operating risk",
    "MARKET_EARNINGS_RISK": "Market/earnings risk",
}

RISK_KEYWORDS = [
    keyword for keywords in RISK_KEYWORD_GROUPS.values() for keyword in keywords
] + ["debt concern", "regulatory risk", "warning", "criminal"]


def _safe_text(value: Any) -> str:
    """Return a lowercase-safe string fragment."""
    if value is None:
        return ""
    return str(value)


def build_risk_text(article: dict[str, Any]) -> str:
    """Combine article text fields used for risk keyword detection."""
    if not isinstance(article, dict):
        return ""
    parts = [
        _safe_text(article.get("title")),
        _safe_text(article.get("description")),
        _safe_text(article.get("clean_text")),
        _safe_text(article.get("summary")),
    ]
    return " ".join(part for part in parts if part).lower()


def _keyword_matches(text: str, keyword: str) -> bool:
    """Return whether a keyword or phrase appears as a word-bounded match."""
    if not text or not keyword:
        return False
    pattern = rf"(?<!\w){re.escape(keyword.lower())}(?!\w)"
    return re.search(pattern, text) is not None


def detect_risk_keywords(text: str) -> list[str]:
    """Return risk keywords found in searchable text."""
    matches: list[str] = []
    for keyword in RISK_KEYWORDS:
        if _keyword_matches(text, keyword) and keyword not in matches:
            matches.append(keyword)
    return matches


def classify_risk_reason(matched_keywords: list[str]) -> str:
    """Create a readable informational reason from matched risk keywords."""
    if not matched_keywords:
        return ""

    group_matches: list[str] = []
    for group, keywords in RISK_KEYWORD_GROUPS.items():
        matches = [keyword for keyword in matched_keywords if keyword in keywords]
        if matches:
            label = RISK_GROUP_LABELS[group]
            group_matches.append(f"{label}: {', '.join(matches[:4])}")

    if group_matches:
        return "; ".join(group_matches[:2])

    return f"Possible warning signal: {', '.join(matched_keywords[:4])}"


def detect_article_risk(article: dict[str, Any]) -> dict[str, Any]:
    """Set article-level risk fields based on transparent keyword rules."""
    if not isinstance(article, dict):
        return {}

    text = build_risk_text(article)
    matched_keywords = detect_risk_keywords(text)

    article["risk_keywords"] = matched_keywords
    if matched_keywords:
        article["risk_flag"] = True
        article["risk_reason"] = classify_risk_reason(matched_keywords)
    else:
        article["risk_flag"] = False
        article["risk_reason"] = ""

    return article


def detect_risks(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply keyword risk detection to a list of articles."""
    processed: list[dict[str, Any]] = []
    flagged = 0

    for article in articles or []:
        try:
            result = detect_article_risk(article)
            if result:
                flagged += int(bool(result.get("risk_flag")))
                processed.append(result)
        except Exception as exc:
            logger.warning("Skipping article after risk detection error: %s", exc)

    logger.info("Risk detection flagged %s articles.", flagged)
    return processed
