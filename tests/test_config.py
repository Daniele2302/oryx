from pathlib import Path

from src.config import get_settings


def test_get_settings_defaults_and_optional_keys_do_not_crash():
    settings = get_settings()

    assert settings.max_articles_per_run == 40
    assert settings.project_root.exists()
    assert settings.data_dir is not None
    assert settings.cache_dir is not None
    assert settings.exports_dir is not None
    assert settings.logs_dir is not None
    assert isinstance(settings.exports_dir, Path)

    assert settings.has_marketaux() is False
    assert settings.has_finnhub() is False
    assert settings.has_alpha_vantage() is False
    assert settings.has_fmp() is False
