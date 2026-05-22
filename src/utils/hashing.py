"""Hashing helpers for stable article identifiers, cache keys, and deduplication fingerprints."""

from __future__ import annotations

import hashlib


def sha256_text(value: str) -> str:
    """Return a stable SHA256 hex digest for a string."""
    normalized = value.strip().encode("utf-8")
    return hashlib.sha256(normalized).hexdigest()
