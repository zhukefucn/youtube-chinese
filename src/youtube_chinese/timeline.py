"""Audio fitting and subtitle timeline helpers."""

from __future__ import annotations

import wave
from pathlib import Path
from typing import Iterable, Sequence

from .translator import TranslatedSegment


def _timestamp(seconds: float) -> str:
    millis = round(max(0.0, seconds) * 1000)
    hours, remainder = divmod(millis, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    whole_seconds, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{whole_seconds:02d},{millis:03d}"


def write_srt(segments: Iterable[TranslatedSegment], output: Path) -> None:
    rows = []
    for index, segment in enumerate(segments, start=1):
        rows.append(
            f"{index}\n{_timestamp(segment.start)} --> {_timestamp(segment.end)}\n"
            f"{segment.text}\n"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(("\n".join(rows) + "\n") if rows else "", encoding="utf-8")


def fit_audio_to_window(source: Path, start: float, end: float, output: Path) -> None:
    target_seconds = end - start
    if target_seconds <= 0:
        raise ValueError("audio window must have positive duration")
    with wave.open(str(source), "rb") as reader:
        params = reader.getparams()
        if params.sampwidth != 2:
            raise ValueError("only 16-bit PCM WAV is supported")
        source_frames = reader.readframes(params.nframes)
        source_count = params.nframes
    target_count = max(1, round(target_seconds * params.framerate))
    frame_size = params.nchannels * params.sampwidth
    if source_count == 0:
        fitted = b"\x00" * (target_count * frame_size)
    else:
        fitted = bytearray(target_count * frame_size)
        for target_index in range(target_count):
            source_index = min(source_count - 1, int(target_index * source_count / target_count))
            source_start = source_index * frame_size
            target_start = target_index * frame_size
            fitted[target_start : target_start + frame_size] = source_frames[
                source_start : source_start + frame_size
            ]
        fitted = bytes(fitted)
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as writer:
        writer.setparams(params._replace(nframes=target_count))
        writer.writeframes(fitted)


def assemble_audio(
    segments: Sequence[TranslatedSegment], fitted_paths: Sequence[Path], output: Path
) -> None:
    if len(segments) != len(fitted_paths):
        raise ValueError("segments and audio paths must have the same length")
    if not segments:
        raise ValueError("at least one audio segment is required")
    with wave.open(str(fitted_paths[0]), "rb") as first:
        params = first.getparams()
    total_frames = max(1, round(max(item.end for item in segments) * params.framerate))
    buffer = bytearray(total_frames * params.nchannels * params.sampwidth)
    frame_size = params.nchannels * params.sampwidth
    for segment, path in zip(segments, fitted_paths):
        with wave.open(str(path), "rb") as reader:
            if reader.getparams()._replace(nframes=0) != params._replace(nframes=0):
                raise ValueError("all TTS segments must use the same WAV format")
            data = reader.readframes(reader.getnframes())
        start_frame = max(0, round(segment.start * params.framerate))
        end_frame = min(total_frames, start_frame + len(data) // frame_size)
        source_end = (end_frame - start_frame) * frame_size
        offset = start_frame * frame_size
        buffer[offset : offset + source_end] = data[:source_end]
    output.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(output), "wb") as writer:
        writer.setparams(params._replace(nframes=total_frames))
        writer.writeframes(bytes(buffer))
