"""Logging setup helpers for console and file-based pipeline diagnostics."""

from __future__ import annotations

import logging
import sys
from pathlib import Path


def configure_logging(
    log_dir: str | Path = "logs",
    log_level: str = "INFO",
    logger_name: str = "finance_news_pipeline",
) -> logging.Logger:
    """Configure console and file logging without adding duplicate handlers."""
    logger = logging.getLogger(logger_name)
    logger.setLevel(_resolve_log_level(log_level))
    logger.propagate = False

    log_path = Path(log_dir) / "pipeline.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    if not _has_handler(logger, logging.StreamHandler, stream=sys.stdout):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(_resolve_log_level(log_level))
        logger.addHandler(console_handler)

    if not _has_file_handler(logger, log_path):
        file_handler = logging.FileHandler(log_path, encoding="utf-8")
        file_handler.setFormatter(formatter)
        file_handler.setLevel(_resolve_log_level(log_level))
        logger.addHandler(file_handler)

    return logger


def _resolve_log_level(log_level: str) -> int:
    """Return a logging module level, defaulting to INFO for unknown values."""
    return getattr(logging, log_level.upper(), logging.INFO)


def _has_handler(
    logger: logging.Logger,
    handler_type: type[logging.Handler],
    stream: object | None = None,
) -> bool:
    """Check whether a logger already has a compatible non-file handler."""
    for handler in logger.handlers:
        if not isinstance(handler, handler_type) or isinstance(handler, logging.FileHandler):
            continue
        if stream is None or getattr(handler, "stream", None) is stream:
            return True
    return False


def _has_file_handler(logger: logging.Logger, log_path: Path) -> bool:
    """Check whether a logger already writes to the requested file."""
    target = log_path.resolve()
    for handler in logger.handlers:
        if isinstance(handler, logging.FileHandler):
            try:
                if Path(handler.baseFilename).resolve() == target:
                    return True
            except OSError:
                continue
    return False
