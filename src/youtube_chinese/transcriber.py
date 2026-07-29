"""Local faster-whisper adapter."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from .config import AppConfig
from .subtitles import Segment


def transcribe(
    path: Path,
    config: AppConfig,
    model_factory: Callable[..., Any] | None = None,
) -> list[Segment]:
    if model_factory is None:
        from faster_whisper import WhisperModel

        model_factory = WhisperModel
    model = model_factory(
        config.whisper_model,
        device=config.device,
        compute_type=config.whisper_compute_type,
    )
    chunks, _ = model.transcribe(str(path), vad_filter=True, word_timestamps=True)
    segments: list[Segment] = []
    for index, chunk in enumerate(chunks, start=1):
        text = (getattr(chunk, "text", "") or "").strip()
        start = float(getattr(chunk, "start", 0.0))
        end = float(getattr(chunk, "end", start))
        if text and end > start:
            segments.append(Segment(f"seg-{index:04d}", start, end, text))
    return segments
