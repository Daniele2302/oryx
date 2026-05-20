"""Configuration management for the finance news pipeline.

Settings are intentionally simple and local-first. Environment variables are
loaded from an optional `.env` file, but the project works without one.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


def _project_root() -> Path:
    """Return the repository root based on this file location."""
    return Path(__file__).resolve().parents[1]


def _get_int(name: str, default: int) -> int:
    """Read an integer environment variable, falling back on invalid values."""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default

    try:
        return int(value)
    except ValueError:
        return default


def _get_float(name: str, default: float) -> float:
    """Read a float environment variable, falling back on invalid values."""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default

    try:
        return float(value)
    except ValueError:
        return default


def _get_bool(name: str, default: bool) -> bool:
    """Read a boolean environment variable using common true/false strings."""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return default

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _get_optional_secret(name: str) -> str | None:
    """Read an optional secret without treating blank placeholders as present."""
    value = os.getenv(name)
    if value is None or value.strip() == "":
        return None
    return value.strip()


@dataclass(frozen=True)
class Settings:
    """Runtime settings for local finance news pipeline execution."""

    project_root: Path = field(default_factory=_project_root)
    data_dir: Path | None = None
    raw_data_dir: Path | None = None
    processed_data_dir: Path | None = None
    cache_dir: Path | None = None
    reference_dir: Path | None = None
    exports_dir: Path | None = None
    logs_dir: Path | None = None
    log_file_path: Path | None = None

    default_language: str = "en"
    max_articles_per_run: int = 40
    max_raw_articles_per_source: int = 100
    request_timeout_seconds: int = 15
    request_pause_seconds: float = 1.0
    cache_enabled: bool = True
    summary_method: str = "local"
    local_summarization_model: str = "sshleifer/distilbart-cnn-12-6"
    max_summary_input_chars: int = 4000
    min_text_chars_for_model: int = 300
    summary_max_length: int = 90
    summary_min_length: int = 25
    enable_rss: bool = True
    enable_yahoo_finance: bool = True
    enable_gdelt: bool = True
    enable_source_registry: bool = True
    enable_financial_news_sources: bool = True
    enable_central_bank_sources: bool = True
    enable_international_institution_sources: bool = True
    enable_cautious_publisher_sources: bool = False
    enable_startup_deals_optional_sources: bool = False
    default_gdelt_timespan: str = "1d"
    default_gdelt_max_records: int = 100
    default_rss_max_items: int = 30
    max_items_per_rss_source: int = 20

    marketaux_api_key: str | None = None
    finnhub_api_key: str | None = None
    alpha_vantage_api_key: str | None = None
    fmp_api_key: str | None = None
    hf_api_token: str | None = None
    gemini_api_key: str | None = None
    groq_api_key: str | None = None
    openrouter_api_key: str | None = None

    def __post_init__(self) -> None:
        """Fill derived paths after dataclass initialization."""
        data_dir = self.data_dir or self.project_root / "data"
        logs_dir = self.logs_dir or self.project_root / "logs"

        object.__setattr__(self, "data_dir", data_dir)
        object.__setattr__(self, "raw_data_dir", self.raw_data_dir or data_dir / "raw")
        object.__setattr__(
            self, "processed_data_dir", self.processed_data_dir or data_dir / "processed"
        )
        object.__setattr__(self, "cache_dir", self.cache_dir or data_dir / "cache")
        object.__setattr__(self, "reference_dir", self.reference_dir or data_dir / "reference")
        object.__setattr__(self, "exports_dir", self.exports_dir or data_dir / "exports")
        object.__setattr__(self, "logs_dir", logs_dir)
        object.__setattr__(self, "log_file_path", self.log_file_path or logs_dir / "pipeline.log")

    def has_marketaux(self) -> bool:
        """Return whether Marketaux credentials are configured."""
        return self.marketaux_api_key is not None

    def has_finnhub(self) -> bool:
        """Return whether Finnhub credentials are configured."""
        return self.finnhub_api_key is not None

    def has_alpha_vantage(self) -> bool:
        """Return whether Alpha Vantage credentials are configured."""
        return self.alpha_vantage_api_key is not None

    def has_fmp(self) -> bool:
        """Return whether Financial Modeling Prep credentials are configured."""
        return self.fmp_api_key is not None

    def has_huggingface_api(self) -> bool:
        """Return whether Hugging Face API credentials are configured."""
        return self.hf_api_token is not None

    def has_gemini(self) -> bool:
        """Return whether Gemini credentials are configured."""
        return self.gemini_api_key is not None

    def has_groq(self) -> bool:
        """Return whether Groq credentials are configured."""
        return self.groq_api_key is not None

    def has_openrouter(self) -> bool:
        """Return whether OpenRouter credentials are configured."""
        return self.openrouter_api_key is not None


def get_settings() -> Settings:
    """Load environment variables and return a populated Settings object."""
    root = _project_root()
    load_dotenv(root / ".env")

    return Settings(
        project_root=root,
        max_articles_per_run=_get_int("MAX_ARTICLES_PER_RUN", 40),
        max_raw_articles_per_source=_get_int("MAX_RAW_ARTICLES_PER_SOURCE", 100),
        request_timeout_seconds=_get_int("REQUEST_TIMEOUT_SECONDS", 15),
        request_pause_seconds=_get_float("REQUEST_PAUSE_SECONDS", 1.0),
        cache_enabled=_get_bool("CACHE_ENABLED", True),
        summary_method=os.getenv("SUMMARY_METHOD", "local").strip() or "local",
        local_summarization_model=(
            os.getenv("LOCAL_SUMMARIZATION_MODEL", "sshleifer/distilbart-cnn-12-6").strip()
            or "sshleifer/distilbart-cnn-12-6"
        ),
        max_summary_input_chars=_get_int("MAX_SUMMARY_INPUT_CHARS", 4000),
        min_text_chars_for_model=_get_int("MIN_TEXT_CHARS_FOR_MODEL", 300),
        summary_max_length=_get_int("SUMMARY_MAX_LENGTH", 90),
        summary_min_length=_get_int("SUMMARY_MIN_LENGTH", 25),
        enable_rss=_get_bool("ENABLE_RSS", True),
        enable_yahoo_finance=_get_bool("ENABLE_YAHOO_FINANCE", True),
        enable_gdelt=_get_bool("ENABLE_GDELT", True),
        enable_source_registry=_get_bool("ENABLE_SOURCE_REGISTRY", True),
        enable_financial_news_sources=_get_bool("ENABLE_FINANCIAL_NEWS_SOURCES", True),
        enable_central_bank_sources=_get_bool("ENABLE_CENTRAL_BANK_SOURCES", True),
        enable_international_institution_sources=_get_bool(
            "ENABLE_INTERNATIONAL_INSTITUTION_SOURCES", True
        ),
        enable_cautious_publisher_sources=_get_bool("ENABLE_CAUTIOUS_PUBLISHER_SOURCES", False),
        enable_startup_deals_optional_sources=_get_bool(
            "ENABLE_STARTUP_DEALS_OPTIONAL_SOURCES", False
        ),
        default_gdelt_timespan=os.getenv("DEFAULT_GDELT_TIMESPAN", "1d").strip() or "1d",
        default_gdelt_max_records=_get_int("DEFAULT_GDELT_MAX_RECORDS", 100),
        default_rss_max_items=_get_int("DEFAULT_RSS_MAX_ITEMS", 30),
        max_items_per_rss_source=_get_int("MAX_ITEMS_PER_RSS_SOURCE", 20),
        marketaux_api_key=_get_optional_secret("MARKETAUX_API_KEY"),
        finnhub_api_key=_get_optional_secret("FINNHUB_API_KEY"),
        alpha_vantage_api_key=_get_optional_secret("ALPHA_VANTAGE_API_KEY"),
        fmp_api_key=_get_optional_secret("FMP_API_KEY"),
        hf_api_token=_get_optional_secret("HF_API_TOKEN"),
        gemini_api_key=_get_optional_secret("GEMINI_API_KEY"),
        groq_api_key=_get_optional_secret("GROQ_API_KEY"),
        openrouter_api_key=_get_optional_secret("OPENROUTER_API_KEY"),
    )
