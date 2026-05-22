"""Base connector interfaces and shared source-fetching contracts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

from src.models import Article


@dataclass
class BaseConnector(ABC):
    """Abstract base class for legal news source connectors."""

    source_name: str
    source_type: str

    @abstractmethod
    def fetch(self) -> list[Article]:
        """Fetch and normalize source items into Article objects."""
        raise NotImplementedError

    def normalize_item(self, item: Any) -> Article | None:
        """Normalize one source-specific item into an Article when supported."""
        raise NotImplementedError
