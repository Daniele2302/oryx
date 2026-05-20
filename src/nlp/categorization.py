"""Rule-based article categorization for finance news sections."""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any


logger = logging.getLogger("finance_news_pipeline")

CATEGORIES = [
    "TOP PICKS",
    "AI STOCKS",
    "DEALS",
    "ALPHA SCORE",
    "RISK ALERTS",
    "DAILY BRIEF",
]

CATEGORY_KEYWORDS = {
    "AI STOCKS": [
        "artificial intelligence",
        "ai",
        "generative ai",
        "machine learning",
        "data center",
        "cloud ai",
        "semiconductor",
        "chip",
        "gpu",
        "nvidia",
        "microsoft",
        "alphabet",
        "google",
        "amazon web services",
        "aws",
        "meta",
        "openai",
        "oracle",
        "broadcom",
        "amd",
        "supermicro",
        "software automation",
    ],
    "DEALS": [
        "merger",
        "acquisition",
        "acquire",
        "takeover",
        "deal",
        "m&a",
        "private equity",
        "venture capital",
        "vc",
        "funding round",
        "series a",
        "series b",
        "series c",
        "startup funding",
        "ipo",
        "buyout",
        "strategic investment",
        "stake",
        "partnership",
        "joint venture",
    ],
    "RISK ALERTS": [
        "fraud",
        "lawsuit",
        "investigation",
        "sec probe",
        "probe",
        "bankruptcy",
        "default",
        "downgrade",
        "profit warning",
        "layoffs",
        "regulatory risk",
        "debt concern",
        "accounting issue",
        "short seller",
        "short seller report",
        "missed earnings",
        "guidance cut",
        "liquidity concern",
        "delisting",
        "sanctions",
        "antitrust",
        "data breach",
        "cyberattack",
        "recall",
        "restatement",
        "going concern",
    ],
    "DAILY BRIEF": [
        "federal reserve",
        "fed",
        "ecb",
        "european central bank",
        "bank of england",
        "boj",
        "bank of japan",
        "central bank",
        "interest rates",
        "inflation",
        "cpi",
        "ppi",
        "yields",
        "treasury",
        "bonds",
        "oil",
        "gold",
        "commodities",
        "forex",
        "dollar",
        "euro",
        "recession",
        "gdp",
        "unemployment",
        "jobs report",
        "markets",
        "stock futures",
        "wall street",
        "global markets",
        "monetary policy",
    ],
    "ALPHA SCORE": [
        "earnings",
        "revenue",
        "profit",
        "guidance",
        "upgrade",
        "downgrade",
        "analyst rating",
        "price target",
        "margin",
        "sales growth",
        "subscription growth",
        "backlog",
        "order book",
        "dividend",
        "buyback",
        "free cash flow",
        "operating income",
        "eps",
        "beat estimates",
        "missed estimates",
    ],
    "TOP PICKS": [
        "breaking",
        "exclusive",
        "major",
        "record",
        "surges",
        "plunges",
        "beats expectations",
        "misses expectations",
        "launches",
        "announces",
        "expands",
        "cuts",
        "warns",
        "reports",
        "strategic",
        "regulatory",
        "market moving",
    ],
}


def _list_to_text(value: Any) -> str:
    """Convert list fields like tickers/companies into searchable text."""
    if isinstance(value, list):
        return " ".join(str(item) for item in value if item)
    if value is None:
        return ""
    return str(value)


def build_article_text(article: dict[str, Any]) -> str:
    """Build lowercase searchable text for rule-based categorization."""
    if not isinstance(article, dict):
        return ""
    parts = [
        article.get("title"),
        article.get("description"),
        article.get("clean_text"),
        article.get("summary"),
        article.get("source"),
        _list_to_text(article.get("tickers")),
        _list_to_text(article.get("companies")),
    ]
    return " ".join(str(part) for part in parts if part).lower()


def _keyword_matches(text: str, keyword: str) -> bool:
    """Match keywords and phrases while avoiding random word fragments."""
    if not text or not keyword:
        return False
    pattern = rf"(?<!\w){re.escape(keyword.lower())}(?!\w)"
    return re.search(pattern, text) is not None


def score_category(text: str, keywords: list[str]) -> int:
    """Score a category based on keyword and phrase matches."""
    score = 0
    for keyword in keywords:
        if _keyword_matches(text, keyword):
            score += 2 if " " in keyword or len(keyword) > 6 else 1
    return score


def _category_scores(text: str) -> dict[str, int]:
    """Return scores for every configured category."""
    return {
        category: score_category(text, keywords)
        for category, keywords in CATEGORY_KEYWORDS.items()
    }


def _has_entities(article: dict[str, Any]) -> bool:
    """Return whether an article has ticker or company matches."""
    return bool(article.get("tickers") or article.get("companies"))


def categorize_article(article: dict[str, Any]) -> dict[str, Any]:
    """Assign one primary informational category to an article."""
    if not isinstance(article, dict):
        return {}

    text = build_article_text(article)
    scores = _category_scores(text)
    has_entities = _has_entities(article)

    if article.get("risk_flag") or scores["RISK ALERTS"] > 0:
        category = "RISK ALERTS"
        reason = "Risk-related keyword or prior risk flag detected."
    elif scores["AI STOCKS"] > 0 and has_entities:
        category = "AI STOCKS"
        reason = "AI-related keywords with ticker/company context."
    elif scores["DEALS"] > 0:
        category = "DEALS"
        reason = "Deal, funding, M&A, or partnership keyword detected."
    elif scores["DAILY BRIEF"] > 0 and not has_entities:
        category = "DAILY BRIEF"
        reason = "Macro, central bank, markets, or commodities keyword detected."
    elif scores["ALPHA SCORE"] > 0 and has_entities:
        category = "ALPHA SCORE"
        reason = "Earnings, guidance, analyst, or financial performance keyword with entity context."
    elif scores["DAILY BRIEF"] > scores["ALPHA SCORE"]:
        category = "DAILY BRIEF"
        reason = "Macro or market-wide keyword signal."
    else:
        category = "TOP PICKS"
        reason = "Fallback editorial relevance bucket for general finance news."

    article["category"] = category
    article["category_scores"] = scores
    article["category_reason"] = reason
    return article


def categorize_articles(articles: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Categorize articles and log category distribution."""
    categorized: list[dict[str, Any]] = []
    counts: Counter[str] = Counter()

    for article in articles or []:
        try:
            result = categorize_article(article)
            if result:
                categorized.append(result)
                counts[result.get("category", "")] += 1
        except Exception as exc:
            logger.warning("Skipping article after categorization error: %s", exc)

    for category in CATEGORIES:
        if counts.get(category, 0):
            logger.info("Category %s: %s articles.", category, counts[category])

    return categorized
