"""Logging configuration for local pipeline execution."""

from __future__ import annotations

import logging
import sys

from src.config import Settings


LOG_FORMAT = "%(asctime)s | %(levelname)s | %(message)s"
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def setup_logging(settings: Settings) -> logging.Logger:
    """Configure console and file logging without duplicate handlers.

    This function is safe to call more than once, which is useful when running
    the pipeline repeatedly from a notebook.
    """
    settings.logs_dir.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("finance_news_pipeline")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    formatter = logging.Formatter(LOG_FORMAT, datefmt=DATE_FORMAT)

    log_file = str(settings.log_file_path)
    has_file_handler = any(
        isinstance(handler, logging.FileHandler)
        and getattr(handler, "baseFilename", None) == log_file
        for handler in logger.handlers
    )
    if not has_file_handler:
        file_handler = logging.FileHandler(settings.log_file_path)
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    has_console_handler = any(
        getattr(handler, "_finance_news_console", False) for handler in logger.handlers
    )
    if not has_console_handler:
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(formatter)
        console_handler._finance_news_console = True
        logger.addHandler(console_handler)

    return logger
