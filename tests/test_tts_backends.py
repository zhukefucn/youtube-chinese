from pathlib import Path
import wave

from youtube_chinese.config import AppConfig
from youtube_chinese.tts.piper import PiperTTSBackend


def test_piper_synthesizes_with_local_model(monkeypatch, tmp_path):
    calls = []
    model = tmp_path / "zh.onnx"
    model.write_bytes(b"model")

    def fake_run(args, **kwargs):
        calls.append((args, kwargs))
        with wave.open(args[args.index("--output_file") + 1], "wb") as handle:
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(16000)
            handle.writeframes(b"\0\0" * 160)

    monkeypatch.setattr("youtube_chinese.tts.piper.subprocess.run", fake_run)
    backend = PiperTTSBackend(model, executable="piper")
    output = tmp_path / "out.wav"

    artifact = backend.synthesize("你好，世界", output)

    assert artifact.path == output
    assert output.stat().st_size > 0
    args, kwargs = calls[0]
    assert args[:4] == ["piper", "--model", str(model), "--output_file"]
    assert args[4] == str(output)
    assert kwargs["input"] == "你好，世界\n"


def test_piper_can_reuse_an_in_process_voice(tmp_path):
    model = tmp_path / "zh.onnx"
    model.write_bytes(b"model")

    class FakeVoice:
        def synthesize_wav(self, text, handle, **_kwargs):
            handle.setnchannels(1)
            handle.setsampwidth(2)
            handle.setframerate(16000)
            handle.writeframes(b"\0\0" * 160)

    backend = PiperTTSBackend(model, voice_factory=lambda _path: FakeVoice())
    first = backend.synthesize("你好", tmp_path / "one.wav")
    second = backend.synthesize("世界", tmp_path / "two.wav")

    assert first.duration == second.duration == 0.01
