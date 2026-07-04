"""Settings tests."""

import pytest

from app.core.config import Environment, Settings, get_settings


class TestSettings:
    def test_defaults_are_local(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.delenv("ENVIRONMENT", raising=False)
        settings = Settings(_env_file=None)
        assert settings.environment == Environment.LOCAL
        assert settings.is_production is False
        assert settings.default_llm_provider == "groq"

    def test_env_override(self, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setenv("ENVIRONMENT", "production")
        monkeypatch.setenv("LOG_LEVEL", "debug")
        settings = Settings(_env_file=None)
        assert settings.is_production is True
        assert settings.log_level == "DEBUG"  # normalised to upper case

    def test_invalid_log_level_rejected(self) -> None:
        with pytest.raises(ValueError):
            Settings(_env_file=None, log_level="verbose")

    def test_get_settings_is_cached(self) -> None:
        assert get_settings() is get_settings()
