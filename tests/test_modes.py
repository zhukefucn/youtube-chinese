import shutil
import subprocess
import wave
from pathlib import Path

import pytest

from youtube_chinese.media import mux_video, verify_no_original_audio
from youtube_chinese.sidecar import build_mpv_command


pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is required")


def _make_wav(path: Path, frequency: int) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        frame = b"\x00\x00" if frequency == 0 else b"\x10\x00"
        handle.writeframes(frame * 16000)


def _make_source_video(path: Path, audio: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    assert ffmpeg is not None
    command = ["cmd.exe", "/d", "/c", ffmpeg] if ffmpeg.lower().endswith((".cmd", ".bat")) else [ffmpeg]
    subprocess.run(
        [
            *command, "-y", "-loglevel", "error", "-f", "lavfi",
            "-i", "color=c=blue:s=320x180:d=1", "-i", str(audio),
            "-shortest", "-c:v", "libx264", "-c:a", "aac", str(path),
        ],
        check=True,
    )


def test_video_mux_has_no_original_audio(tmp_path):
    original = tmp_path / "original.wav"
    chinese = tmp_path / "chinese.wav"
    source = tmp_path / "source.mp4"
    output = tmp_path / "dubbed.mp4"
    _make_wav(original, 0)
    _make_wav(chinese, 1)
    _make_source_video(source, original)

    mux_video(source, chinese, output)

    assert output.is_file()
    assert verify_no_original_audio(output)


def test_sidecar_command_uses_external_audio_and_visible_video(tmp_path):
    audio = tmp_path / "chinese.wav"

    command = build_mpv_command("https://example.test/video", audio)

    assert command[0] == "mpv"
    assert "--audio-file" in command
    assert str(audio) in command
    assert "--force-window=immediate" in command
