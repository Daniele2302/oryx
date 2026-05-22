"""SEC EDGAR connector for official company filing metadata and related public disclosures."""

from __future__ import annotations

import argparse
import json
import logging
import time
from typing import Any

import requests

from src.config import settings
from src.connectors.base import BaseConnector
from src.models import Article
from src.utils.hashing import sha256_text

logger = logging.getLogger("finance_news_pipeline")


class SECEdgarConnector(BaseConnector):
    """Minimal connector for SEC EDGAR company submissions metadata."""

    SUBMISSIONS_URL = "https://data.sec.gov/submissions/CIK{cik}.json"

    def __init__(
        self,
        ciks: list[str] | None = None,
        max_filings_per_company: int = 5,
        user_agent: str | None = None,
        request_delay_seconds: float = 0.2,
    ) -> None:
        super().__init__(source_name="SEC EDGAR", source_type="sec_edgar")
        self.ciks = ciks or ["0000320193", "0000789019", "0001652044"]
        self.max_filings_per_company = max(1, max_filings_per_company)
        self.user_agent = user_agent or settings.sec_user_agent
        self.request_delay_seconds = max(0.0, request_delay_seconds)

    def fetch(self) -> list[Article]:
        """Fetch recent SEC filing metadata for configured CIKs."""
        articles: list[Article] = []

        for cik in self.ciks:
            normalized_cik = _normalize_cik(cik)
            try:
                response = requests.get(
                    self.SUBMISSIONS_URL.format(cik=normalized_cik),
                    headers={
                        "User-Agent": self.user_agent,
                        "Accept-Encoding": "gzip, deflate",
                    },
                    timeout=20,
                )
                response.raise_for_status()
                payload = response.json()
            except (requests.RequestException, ValueError) as exc:
                logger.warning("SEC EDGAR fetch failed for CIK %s: %s", cik, exc)
                continue

            articles.extend(self._normalize_company_filings(payload, normalized_cik))
            if self.request_delay_seconds:
                time.sleep(self.request_delay_seconds)

        logger.info("Fetched %s filings from SEC EDGAR", len(articles))
        return articles

    def normalize_item(self, item: dict[str, Any]) -> Article | None:
        """Normalize a prepared SEC filing metadata dictionary."""
        title = _clean_string(item.get("title"))
        url = _clean_string(item.get("url"))
        if not title or not url:
            logger.debug("Skipping SEC filing without title or URL")
            return None

        article = Article(
            id="",
            source=self.source_name,
            source_type=self.source_type,
            title=title,
            url=url,
            published_at=_clean_string(item.get("published_at")),
            description=_clean_string(item.get("description")),
            companies=[_clean_string(item.get("company"))] if _clean_string(item.get("company")) else [],
            topics=[_clean_string(item.get("form"))] if _clean_string(item.get("form")) else [],
            section="SEC filing",
        )
        article.id = sha256_text(article.stable_identity_text())
        return article

    def _normalize_company_filings(self, payload: dict[str, Any], cik: str) -> list[Article]:
        """Convert recent SEC filing arrays into Article objects."""
        company_name = _clean_string(payload.get("name")) or f"CIK {cik}"
        recent = payload.get("filings", {}).get("recent", {})
        forms = recent.get("form", [])
        filing_dates = recent.get("filingDate", [])
        accession_numbers = recent.get("accessionNumber", [])
        primary_documents = recent.get("primaryDocument", [])

        articles: list[Article] = []
        for index, form in enumerate(forms[: self.max_filings_per_company]):
            accession = _safe_list_value(accession_numbers, index)
            primary_document = _safe_list_value(primary_documents, index)
            filing_date = _safe_list_value(filing_dates, index)
            if not accession or not primary_document:
                continue

            accession_path = accession.replace("-", "")
            url = (
                f"https://www.sec.gov/Archives/edgar/data/"
                f"{int(cik)}/{accession_path}/{primary_document}"
            )
            item = {
                "title": f"{company_name} filed {form}",
                "url": url,
                "published_at": filing_date,
                "description": f"SEC EDGAR filing metadata for form {form}.",
                "company": company_name,
                "form": form,
            }
            article = self.normalize_item(item)
            if article is not None:
                articles.append(article)

        return articles


def _normalize_cik(cik: str) -> str:
    """Return a 10-digit SEC CIK string."""
    return str(cik).strip().lstrip("CIK").zfill(10)


def _safe_list_value(values: list[Any], index: int) -> Any:
    """Return a list value by index without raising IndexError."""
    return values[index] if index < len(values) else None


def _clean_string(value: Any) -> str | None:
    """Return a compact string or None."""
    if value is None:
        return None
    text = " ".join(str(value).split())
    return text or None


def fetch_and_print(ciks: list[str] | None = None, limit: int = 3) -> None:
    """Fetch a small SEC EDGAR sample and print normalized filings."""
    connector = SECEdgarConnector(ciks=ciks, max_filings_per_company=limit)
    articles = connector.fetch()[:limit]
    print(json.dumps([article.to_dict() for article in articles], indent=2, ensure_ascii=False))


def main() -> None:
    """Run a small SEC EDGAR connector smoke test."""
    parser = argparse.ArgumentParser(description="Fetch recent SEC EDGAR filing metadata.")
    parser.add_argument("--cik", action="append", dest="ciks", help="Company CIK. May be repeated.")
    parser.add_argument("--limit", type=int, default=3, help="Maximum filings to print.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(name)s | %(message)s")
    fetch_and_print(ciks=args.ciks, limit=args.limit)


if __name__ == "__main__":
    main()
