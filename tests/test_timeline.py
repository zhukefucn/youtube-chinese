import wave
from pathlib import Path

import pytest

from youtube_chinese.timeline import fit_audio_to_window, write_srt
from youtube_chinese.translator import TranslatedSegment


def _tone(path: Path, seconds: float) -> None:
    frames = int(16000 * seconds)
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes((b"\x00\x00") * frames)


def _duration(path: Path) -> float:
    with wave.open(str(path), "rb") as handle:
        return handle.getnframes() / handle.getframerate()


def test_write_srt_formats_millisecond_timestamps(tmp_path):
    output = tmp_path / "translated.srt"
    write_srt([TranslatedSegment("seg-0001", 1.25, 3.5, "你好")], output)

    assert output.read_text(encoding="utf-8") == "1\n00:00:01,250 --> 00:00:03,500\n你好\n\n"


def test_fit_audio_pads_short_audio_to_segment_window(tmp_path):
    source = tmp_path / "source.wav"
    output = tmp_path / "fitted.wav"
    _tone(source, 0.25)

    fit_audio_to_window(source, 2.0, 3.0, output)

    assert _duration(output) == pytest.approx(1.0, abs=0.001)


def test_fit_audio_rejects_empty_window(tmp_path):
    source = tmp_path / "source.wav"
    _tone(source, 0.25)

    with pytest.raises(ValueError, match="window"):
        fit_audio_to_window(source, 2.0, 2.0, tmp_path / "fitted.wav")
