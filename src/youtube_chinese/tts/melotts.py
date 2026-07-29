from __future__ import annotations

import wave
from pathlib import Path

from .base import AudioArtifact, TTSBackend


class MeloTTSBackend(TTSBackend):
    def __init__(self, device: str = "cpu"):
        self.device = device
        self._model = None
        self._speaker_id = None

    def _load(self):
        from melo.api import TTS

        self._model = TTS(language="ZH", device=self.device)
        self._speaker_id = self._model.hps.data.spk2id["ZH"]

    def synthesize(self, text: str, output: Path, speed: float = 1.0) -> AudioArtifact:
        if not text.strip():
            raise ValueError("TTS text cannot be empty")
        if not 0.5 <= speed <= 2.0:
            raise ValueError("TTS speed must be between 0.5 and 2.0")
        if self._model is None:
            self._load()
        output.parent.mkdir(parents=True, exist_ok=True)
        self._model.tts_to_file(text, self._speaker_id, str(output), speed=speed)
        with wave.open(str(output), "rb") as handle:
            duration = handle.getnframes() / handle.getframerate()
        return AudioArtifact(output, duration)
