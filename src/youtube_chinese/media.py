"""FFmpeg muxing and post-output stream checks."""

from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path


class MediaError(RuntimeError):
    """Raised when FFmpeg cannot create or inspect media."""


def _ffmpeg() -> list[str]:
    executable = shutil.which("ffmpeg")
    if executable is None:
        raise MediaError("ffmpeg is required; install it and put it on PATH")
    if executable.lower().endswith((".cmd", ".bat")):
        return ["cmd.exe", "/d", "/c", executable]
    return [executable]


def mux_video(source_video: Path, chinese_audio: Path, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            *_ffmpeg(), "-y", "-i", str(source_video), "-i", str(chinese_audio),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
            "-shortest", "-metadata:s:a:0", "language=zho", str(output),
        ],
        check=True,
        capture_output=True,
        text=True,
    )


def inspect_streams(path: Path) -> dict[str, int]:
    result = subprocess.run(
        [*_ffmpeg(), "-hide_banner", "-i", str(path)],
        check=False,
        capture_output=True,
        text=True,
    )
    text = result.stderr
    return {
        "video": len(re.findall(r"Stream #\d+:\d+.*?Video:", text)),
        "audio": len(re.findall(r"Stream #\d+:\d+.*?Audio:", text)),
    }


def verify_no_original_audio(path: Path) -> bool:
    streams = inspect_streams(path)
    return streams["video"] == 1 and streams["audio"] == 1
