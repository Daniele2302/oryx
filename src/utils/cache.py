"""Lightweight file-cache helpers for respectful source access without using a local database."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_json_cache(path: str | Path) -> dict[str, Any]:
    """Load a JSON cache file, returning an empty cache if it is missing or invalid."""
    cache_path = Path(path)
    if not cache_path.exists():
        return {}

    try:
        with cache_path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError):
        return {}

    return data if isinstance(data, dict) else {}


def save_json_cache(path: str | Path, data: dict[str, Any]) -> None:
    """Save a dictionary to a JSON cache file."""
    cache_path = Path(path)
    cache_path.parent.mkdir(parents=True, exist_ok=True)

    with cache_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, sort_keys=True)


def get_from_cache(cache: dict[str, Any], key: str) -> Any:
    """Return a cached value by key, or None when the key is absent."""
    return cache.get(key)


def set_in_cache(cache: dict[str, Any], key: str, value: Any) -> dict[str, Any]:
    """Set a cache value and return the cache for convenient chaining."""
    cache[key] = value
    return cache
