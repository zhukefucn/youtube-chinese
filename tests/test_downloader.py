from youtube_chinese import downloader
from pathlib import Path


def test_windows_cmd_shim_is_invoked_through_cmd(monkeypatch):
    monkeypatch.setattr(downloader.shutil, "which", lambda _name: r"C:\tools\yt-dlp.CMD")

    assert downloader._yt_dlp_command() == ["cmd.exe", "/d", "/c", r"C:\tools\yt-dlp.CMD"]


def test_video_download_prefers_video_container_over_audio_webm():
    matches = [Path("source.f251.webm"), Path("source.f399.mp4")]

    assert downloader._select_video_artifact(matches) == Path("source.f399.mp4")
