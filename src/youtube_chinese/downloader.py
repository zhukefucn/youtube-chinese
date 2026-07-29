"""Small, explicit yt-dlp wrappers used by the three modes."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path


class DownloadError(RuntimeError):
    """Raised when an external media tool cannot complete an operation."""


def _select_video_artifact(matches: list[Path]) -> Path:
    preferred = [item for item in matches if item.suffix.lower() in {".mp4", ".mkv", ".mov"}]
    if preferred:
        return sorted(preferred)[0]
    if matches:
        return sorted(matches)[0]
    raise DownloadError("yt-dlp reported success but no video artifact was created")


def _ffmpeg_command() -> list[str]:
    executable = shutil.which("ffmpeg")
    if executable is None:
        raise DownloadError("ffmpeg is required to merge separate video/audio streams")
    if executable.lower().endswith((".cmd", ".bat")):
        return ["cmd.exe", "/d", "/c", executable]
    return [executable]


def _merge_separate_streams(video: Path, audio: Path, output: Path) -> Path:
    subprocess.run(
        [*_ffmpeg_command(), "-y", "-i", str(video), "-i", str(audio),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", str(output)],
        check=True,
        capture_output=True,
        text=True,
    )
    return output


def _yt_dlp() -> str:
    executable = shutil.which("yt-dlp")
    if executable is None:
        raise DownloadError("yt-dlp is required; install it with pip install yt-dlp")
    return executable


def _yt_dlp_command() -> list[str]:
    executable = _yt_dlp()
    if executable.lower().endswith((".cmd", ".bat")):
        return ["cmd.exe", "/d", "/c", executable]
    return [executable]


def _run(args: list[str]) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, check=True, text=True, capture_output=True)
    except subprocess.CalledProcessError as exc:
        message = (exc.stderr or exc.stdout or "yt-dlp failed").strip()
        raise DownloadError(message[-1000:]) from exc


def download_audio(url: str, workdir: Path) -> Path:
    workdir.mkdir(parents=True, exist_ok=True)
    output = workdir / "source.%(ext)s"
    _run([*_yt_dlp_command(), "--no-playlist", "-f", "bestaudio", "-o", str(output), url])
    matches = sorted(workdir.glob("source.*"))
    if not matches:
        raise DownloadError("yt-dlp reported success but no audio artifact was created")
    return matches[0]


def download_video(url: str, workdir: Path) -> Path:
    workdir.mkdir(parents=True, exist_ok=True)
    output = workdir / "source.%(ext)s"
    _run(
        [
            *_yt_dlp_command(),
            "--no-playlist",
            "-f",
            "bestvideo+bestaudio/best",
            "--merge-output-format",
            "mp4",
            "-o",
            str(output),
            url,
        ]
    )
    matches = sorted(workdir.glob("source.*"))
    selected = _select_video_artifact(matches)
    if selected.suffix.lower() in {".mp4", ".mkv", ".mov"}:
        audio_candidates = [item for item in matches if item != selected and item.suffix.lower() in {".webm", ".m4a", ".opus"}]
        if audio_candidates:
            return _merge_separate_streams(selected, sorted(audio_candidates)[0], workdir / "source-merged.mp4")
    return selected


def resolve_video_stream(url: str) -> str:
    result = _run([*_yt_dlp_command(), "--no-playlist", "-f", "bestvideo", "-g", url])
    stream = result.stdout.strip().splitlines()[0] if result.stdout.strip() else ""
    if not stream:
        raise DownloadError("yt-dlp returned no video stream URL")
    return stream
