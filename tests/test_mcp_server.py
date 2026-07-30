from pathlib import Path

import pytest

from youtube_chinese.pipeline import OutputBundle


def test_mcp_dub_requires_explicit_authorization():
    from youtube_chinese.mcp_server import youtube_chinese_dub

    with pytest.raises(ValueError, match="authorized"):
        youtube_chinese_dub(
            "https://example.test/video",
            mode="audio-only",
            profile="cpu",
            authorized=False,
        )


def test_mcp_dub_returns_audio_only_artifacts(monkeypatch, tmp_path):
    from youtube_chinese import mcp_server

    audio = tmp_path / "chinese.wav"
    subtitle = tmp_path / "chinese.srt"
    audio.write_bytes(b"wav")
    subtitle.write_text("subtitle", encoding="utf-8")
    bundle = OutputBundle("audio-only", tmp_path, None, audio, subtitle)
    monkeypatch.setattr(mcp_server, "run_audio_only", lambda *args, **kwargs: bundle)

    result = mcp_server.youtube_chinese_dub(
        "https://example.test/video", "audio-only", "cpu", True, str(tmp_path)
    )

    assert result["mode"] == "audio-only"
    assert result["video"] is None
    assert result["audio"] == str(audio)
    assert result["original"] is None


def test_mcp_sidecar_does_not_launch_gui(monkeypatch, tmp_path):
    from youtube_chinese import mcp_server

    audio = tmp_path / "chinese.wav"
    subtitle = tmp_path / "chinese.srt"
    audio.write_bytes(b"wav")
    subtitle.write_text("subtitle", encoding="utf-8")
    bundle = OutputBundle("audio-only", tmp_path, None, audio, subtitle, ["mpv", "..."])
    launched = []
    monkeypatch.setattr(mcp_server, "run_sidecar", lambda *args, **kwargs: bundle)
    monkeypatch.setattr(mcp_server, "launch_sidecar", lambda *args, **kwargs: launched.append(True))

    result = mcp_server.youtube_chinese_dub(
        "https://example.test/video", "sidecar", "cpu", True, str(tmp_path)
    )

    assert result["sidecar_command"] == ["mpv", "..."]
    assert launched == []
