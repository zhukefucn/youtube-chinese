import wave
from pathlib import Path

from youtube_chinese.config import load_config
from youtube_chinese.pipeline import run_video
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


def test_video_pipeline_preserves_source_and_publishes_unique_outputs(monkeypatch, tmp_path):
    config_dir = tmp_path / "config"
    config_dir.mkdir()
    monkeypatch.setenv("YOUTUBE_CHINESE_CONFIG_DIR", str(config_dir))
    monkeypatch.setenv("YOUTUBE_CHINESE_WORK_ROOT", str(tmp_path / "work"))
    monkeypatch.setenv("YOUTUBE_CHINESE_OUTPUT_ROOT", str(tmp_path / "output"))
    config = load_config()
    source = tmp_path / "downloaded-source.mp4"
    source.write_bytes(b"original-video")
    monkeypatch.setattr("youtube_chinese.pipeline.download_video", lambda _url, _work: source)
    monkeypatch.setattr(
        "youtube_chinese.pipeline.transcribe",
        lambda _path, _config: [Segment("seg-0001", 0.0, 1.0, "Hello")],
    )
    monkeypatch.setattr("youtube_chinese.pipeline.mux_video", lambda _source, _audio, output: output.write_bytes(b"dubbed-video"))

    first = run_video(
        "https://example.test/one",
        config,
        translator_factory=lambda _config: FakeTranslator(),
        tts_factory=lambda _config: FakeTTS(),
    )
    second = run_video(
        "https://example.test/two",
        config,
        translator_factory=lambda _config: FakeTranslator(),
        tts_factory=lambda _config: FakeTTS(),
    )

    assert first.workdir != second.workdir
    assert first.original_path == first.workdir / "original.mp4"
    assert first.original_path.read_bytes() == b"original-video"
    assert first.video_path is not None and first.video_path.is_file()
    assert first.video_path.parent == tmp_path / "output"
    assert first.video_path.read_bytes() == b"dubbed-video"
    assert second.video_path is not None and second.video_path != first.video_path
    assert (first.workdir / "chinese-dubbed.mp4").is_file()
