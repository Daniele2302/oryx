"""Smoke-test helpers for fetching small samples from all configured connectors."""

from __future__ import annotations

import logging

from src.connectors.gdelt import GDELTConnector
from src.connectors.sec_edgar import SECEdgarConnector
from src.connectors.yahoo_finance_rss import YahooFinanceRSSConnector
from src.utils.logging_utils import configure_logging


def fetch_connector_counts() -> dict[str, int]:
    """Fetch a small number of items from each connector and return counts."""
    connectors = {
        "yahoo_finance_rss": YahooFinanceRSSConnector(max_articles=3),
        "gdelt": GDELTConnector(max_records=3),
        "sec_edgar": SECEdgarConnector(ciks=["0000320193"], max_filings_per_company=3),
    }

    counts: dict[str, int] = {}
    for name, connector in connectors.items():
        try:
            counts[name] = len(connector.fetch())
        except Exception as exc:
            logging.getLogger("finance_news_pipeline").warning(
                "Connector smoke test failed for %s: %s",
                name,
                exc,
            )
            counts[name] = 0

    return counts


def main() -> None:
    """Print connector fetch counts for a quick local smoke test."""
    configure_logging(log_level="INFO")
    counts = fetch_connector_counts()
    for connector_name, count in counts.items():
        print(f"{connector_name}: {count}")


if __name__ == "__main__":
    main()
