from youtube_chinese import downloader


def test_windows_cmd_shim_is_invoked_through_cmd(monkeypatch):
    monkeypatch.setattr(downloader.shutil, "which", lambda _name: r"C:\tools\yt-dlp.CMD")

    assert downloader._yt_dlp_command() == ["cmd.exe", "/d", "/c", r"C:\tools\yt-dlp.CMD"]
