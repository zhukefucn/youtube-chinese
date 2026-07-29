"""Visible mpv sidecar playback."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class SidecarError(RuntimeError):
    """Raised when mpv is not available or playback fails."""


def build_mpv_command(video_url: str, audio_path: Path) -> list[str]:
    return [
        "mpv",
        "--force-window=immediate",
        "--audio-file",
        str(audio_path),
        "--",
        video_url,
    ]


def launch_sidecar(video_url: str, audio_path: Path) -> int:
    if shutil.which("mpv") is None:
        raise SidecarError("mpv is required for sidecar mode; install mpv and put it on PATH")
    return subprocess.run(build_mpv_command(video_url, audio_path), check=False).returncode
