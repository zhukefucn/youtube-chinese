import wave
from pathlib import Path

from youtube_chinese.config import load_config
from youtube_chinese.pipeline import run_audio_only
from youtube_chinese.subtitles import Segment
from youtube_chinese.translator import TranslatedSegment
from youtube_chinese.tts.base import AudioArtifact


def _write_wav(path: Path, seconds: float = 1.0) -> None:
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(16000)
        handle.writeframes(b"\x00\x00" * int(seconds * 16000))


class FakeTranslator:
    def translate_batch(self, segments):
        return [TranslatedSegment(item.id, item.start, item.end, "你好") for item in segments]


class FakeTTS:
    def synthesize(self, text, output, speed=1.0):
        _write_wav(output, 0.25)
        return AudioArtifact(output, 0.25)


def test_audio_only_pipeline_never_creates_video(monkeypatch, tmp_path):
    config = load_config()
    source = tmp_path / "source.wav"
    _write_wav(source)

    monkeypatch.setattr("youtube_chinese.pipeline.download_audio", lambda _url, _work: source)
    monkeypatch.setattr(
        "youtube_chinese.pipeline.transcribe",
        lambda _path, _config: [Segment("seg-0001", 0.0, 1.0, "Hello")],
    )

    bundle = run_audio_only(
        "https://example.test/video",
        config,
        workdir=tmp_path / "task",
        translator_factory=lambda _config: FakeTranslator(),
        tts_factory=lambda _config: FakeTTS(),
    )

    assert bundle.video_path is None
    assert bundle.audio_path is not None and bundle.audio_path.is_file()
    assert bundle.subtitle_path is not None and bundle.subtitle_path.is_file()
    assert not list((tmp_path / "task").glob("*.mp4"))
