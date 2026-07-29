import pytest

from youtube_chinese.config import ConfigError, load_config
from youtube_chinese.cli import main


def test_environment_values_override_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("TRANSLATION_API_KEY", "secret-value")
    monkeypatch.setenv("TRANSLATION_MODEL", "test-model")
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))

    config = load_config()

    assert config.translation_model == "test-model"
    assert config.translation_api_key == "secret-value"
    assert config.device == "cpu"
    assert config.whisper_model == "small"
    assert config.tts_backend == "melotts"


def test_missing_key_is_allowed_until_translation_is_requested(monkeypatch, tmp_path):
    monkeypatch.delenv("TRANSLATION_API_KEY", raising=False)
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))

    config = load_config()

    with pytest.raises(ConfigError, match="TRANSLATION_API_KEY"):
        config.require_translation_key()


def test_secret_is_redacted(monkeypatch, tmp_path):
    monkeypatch.setenv("TRANSLATION_API_KEY", "secret-value")
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))

    config = load_config()

    assert "secret-value" not in config.redacted_dict().__repr__()
    assert config.redacted_dict()["translation_api_key"] == "***redacted***"


def test_doctor_command_prints_redacted_configuration(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("TRANSLATION_API_KEY", "secret-value")
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))

    assert main(["doctor"]) == 0

    output = capsys.readouterr().out
    assert "translation_api_key" in output
    assert "secret-value" not in output
