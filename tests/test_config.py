import json

import pytest

from youtube_chinese.config import ConfigError, load_config
from youtube_chinese.cli import main
from youtube_chinese.pipeline import OutputBundle


def test_environment_values_override_defaults(monkeypatch, tmp_path):
    monkeypatch.setenv("TRANSLATION_API_KEY", "secret-value")
    monkeypatch.setenv("TRANSLATION_MODEL", "test-model")
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))

    config = load_config()

    assert config.translation_model == "test-model"
    assert config.translation_api_key == "secret-value"
    assert config.device == "cpu"
    assert config.whisper_model == "small"
    assert config.tts_backend == "piper"
    assert config.output_root.name == "output"


def test_output_root_can_be_configured(monkeypatch, tmp_path):
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))
    monkeypatch.setenv("YOUTUBE_CHINESE_OUTPUT_ROOT", str(tmp_path / "published"))

    config = load_config()

    assert config.output_root == tmp_path / "published"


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
    assert '"api_key"' in output
    assert "secret-value" not in output


def test_cli_dispatches_audio_only_mode(monkeypatch, tmp_path, capsys):
    bundle = OutputBundle("audio-only", tmp_path, None, tmp_path / "chinese.wav", tmp_path / "chinese.srt")
    monkeypatch.setattr("youtube_chinese.cli.run_audio_only", lambda *_args, **_kwargs: bundle)

    assert main(["https://example.test/video", "--mode", "audio-only"]) == 0

    assert "audio-only" in capsys.readouterr().out


def test_cli_defaults_to_video_mode_and_reports_original(monkeypatch, tmp_path, capsys):
    bundle = OutputBundle(
        "video",
        tmp_path,
        tmp_path / "published.mp4",
        tmp_path / "chinese.wav",
        tmp_path / "chinese.srt",
        original_path=tmp_path / "original.mp4",
    )
    monkeypatch.setattr("youtube_chinese.cli.run_video", lambda *_args, **_kwargs: bundle)

    assert main(["https://example.test/video"]) == 0

    output = json.loads(capsys.readouterr().out)
    assert output["mode"] == "video"
    assert output["original"] == str(tmp_path / "original.mp4")
    assert output["video"] == str(tmp_path / "published.mp4")
