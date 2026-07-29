from youtube_chinese.config import load_config
from youtube_chinese.doctor import doctor_snapshot


def test_doctor_snapshot_is_secret_safe(monkeypatch, tmp_path):
    monkeypatch.setenv("TRANSLATION_API_KEY", "secret-value")
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(tmp_path))
    monkeypatch.setattr("youtube_chinese.doctor._which", lambda name: f"/fake/{name}")
    monkeypatch.setattr("youtube_chinese.doctor._cuda_info", lambda: {"available": False})

    snapshot = doctor_snapshot(load_config())

    assert snapshot["translation"]["api_key"] == "***redacted***"
    assert snapshot["binaries"]["ffmpeg"] == "/fake/ffmpeg"
    assert snapshot["cuda"]["available"] is False
    assert snapshot["tts"]["backend"] == "piper"
    assert "secret-value" not in repr(snapshot)
