from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AudioArtifact:
    path: Path
    duration: float


class TTSBackend(ABC):
    @abstractmethod
    def synthesize(self, text: str, output: Path, speed: float = 1.0) -> AudioArtifact:
        raise NotImplementedError
