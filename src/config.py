"""Configuration loading for environment variables, paths, and runtime settings."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - allows import before dependencies are installed.
    load_dotenv = None


def _as_bool(value: str | bool | None, default: bool) -> bool:
    """Parse common environment-style boolean values."""
    if value is None:
        return default
    if isinstance(value, bool):
        return value

    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default


def _as_int(value: str | None, default: int) -> int:
    """Parse positive integer settings with a safe default."""
    if value is None or value.strip() == "":
        return default

    try:
        parsed = int(value)
    except ValueError:
        return default

    return parsed if parsed > 0 else default


def _as_csv_list(value: str | None, default: list[str]) -> list[str]:
    """Parse a comma-separated environment value."""
    if value is None or value.strip() == "":
        return list(default)
    return [item.strip() for item in value.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    """Runtime settings for the local finance news pipeline."""

    project_root: Path = field(default_factory=lambda: Path(__file__).resolve().parents[1])
    openai_api_key: str = field(default="", repr=False)
    openai_model: str = ""
    max_articles_per_run: int = 40
    max_openai_articles_per_run: int = 40
    cache_enabled: bool = True
    output_dir: Path = field(default_factory=lambda: Path("data/output"))
    log_level: str = "INFO"
    sec_user_agent: str = "finance-news-pipeline/0.1 contact@example.com"
    enabled_sources: list[str] = field(
        default_factory=lambda: [
            "yahoo_finance",
            "marketwatch",
            "nyt_business",
            "cnbc_markets",
            "techcrunch_startups",
            "imf_news",
            "federal_reserve_news",
            "ecb_newsroom",
            "bis",
            "coindesk_markets",
            "gdelt",
            "sec_edgar",
        ]
    )

    @classmethod
    def from_env(cls, env_file: str | Path | None = None) -> "Settings":
        """Load settings from `.env` and process environment variables."""
        project_root = Path(__file__).resolve().parents[1]
        dotenv_path = Path(env_file) if env_file else project_root / ".env"

        if load_dotenv is not None:
            load_dotenv(dotenv_path=dotenv_path, override=False)

        output_dir = Path(os.getenv("OUTPUT_DIR", "data/output"))
        if not output_dir.is_absolute():
            output_dir = project_root / output_dir

        return cls(
            project_root=project_root,
            openai_api_key=os.getenv("OPENAI_API_KEY", ""),
            openai_model=os.getenv("OPENAI_MODEL", ""),
            max_articles_per_run=_as_int(os.getenv("MAX_ARTICLES_PER_RUN"), 40),
            max_openai_articles_per_run=_as_int(
                os.getenv("MAX_OPENAI_ARTICLES_PER_RUN"),
                40,
            ),
            cache_enabled=_as_bool(os.getenv("CACHE_ENABLED"), True),
            output_dir=output_dir,
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            sec_user_agent=os.getenv(
                "SEC_USER_AGENT",
                "finance-news-pipeline/0.1 contact@example.com",
            ),
            enabled_sources=_as_csv_list(
                os.getenv("ENABLED_SOURCES"),
                [
                    "yahoo_finance",
                    "marketwatch",
                    "nyt_business",
                    "cnbc_markets",
                    "techcrunch_startups",
                    "imf_news",
                    "federal_reserve_news",
                    "ecb_newsroom",
                    "bis",
                    "coindesk_markets",
                    "gdelt",
                    "sec_edgar",
                ],
            ),
        )

    @property
    def src_dir(self) -> Path:
        """Return the source package directory."""
        return self.project_root / "src"

    @property
    def data_dir(self) -> Path:
        """Return the local data directory."""
        return self.project_root / "data"

    @property
    def raw_data_dir(self) -> Path:
        """Return the raw data directory."""
        return self.data_dir / "raw"

    @property
    def processed_data_dir(self) -> Path:
        """Return the processed data directory."""
        return self.data_dir / "processed"

    @property
    def cache_dir(self) -> Path:
        """Return the local file-cache directory."""
        return self.data_dir / "cache"

    @property
    def logs_dir(self) -> Path:
        """Return the local logs directory."""
        return self.project_root / "logs"

    def validate(self, use_openai: bool = False) -> None:
        """Validate settings, requiring an API key only for OpenAI enrichment."""
        if use_openai and not self.openai_api_key.strip():
            raise ValueError("OPENAI_API_KEY is required when OpenAI enrichment is enabled.")


settings = Settings.from_env()
