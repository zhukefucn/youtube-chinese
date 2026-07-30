"""Shared orchestration for video, audio-only, and sidecar modes."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable
import shutil

from .cache import Cache
from .config import AppConfig
from .downloader import download_audio, download_video
from .manifest import TaskManifest
from .media import mux_video
from .sidecar import build_mpv_command, launch_sidecar
from .subtitles import Segment
from .tasks import create_task_dir
from .timeline import assemble_audio, fit_audio_to_window, write_srt
from .transcriber import transcribe
from .translator import TranslationClient, TranslatedSegment, translate_segments
from .tts.base import TTSBackend
from .tts.melotts import MeloTTSBackend
from .tts.piper import PiperTTSBackend


def build_tts_backend(config: AppConfig) -> TTSBackend:
    if config.tts_backend == "melotts":
        return MeloTTSBackend(config.device)
    if config.tts_backend == "piper":
        if config.piper_model_path is None:
            raise RuntimeError("PIPER_MODEL_PATH is required when TTS_BACKEND=piper")
        return PiperTTSBackend(config.piper_model_path, executable=config.piper_executable)
    raise ValueError(f"Unsupported TTS_BACKEND: {config.tts_backend}")


@dataclass(frozen=True)
class OutputBundle:
    mode: str
    workdir: Path
    video_path: Path | None
    audio_path: Path | None
    subtitle_path: Path | None
    sidecar_command: list[str] | None = None
    original_path: Path | None = None


def _task_dir(config: AppConfig, url: str, mode: str, workdir: Path | None) -> Path:
    if workdir is not None:
        workdir.mkdir(parents=True, exist_ok=True)
        return workdir
    _, task_dir = create_task_dir(config.work_root, url, mode)
    return task_dir


def _preserve_original(source: Path, task_dir: Path) -> Path:
    original = task_dir / "original.mp4"
    if source.resolve() != original.resolve():
        shutil.copy2(source, original)
    return original


def _publish_video(task_video: Path, config: AppConfig, task_dir: Path) -> Path:
    config.output_root.mkdir(parents=True, exist_ok=True)
    base = config.output_root / f"chinese-dubbed-{task_dir.name}.mp4"
    published = base
    suffix = 1
    while published.exists():
        suffix += 1
        published = config.output_root / f"chinese-dubbed-{task_dir.name}-{suffix}.mp4"
    shutil.copy2(task_video, published)
    return published


def _default_translator(config: AppConfig) -> TranslationClient:
    return TranslationClient(
        config.translation_base_url,
        config.translation_model,
        config.require_translation_key(),
    )


def _process_audio(
    source: Path,
    config: AppConfig,
    workdir: Path,
    *,
    translator_factory: Callable[[AppConfig], object] | None,
    tts_factory: Callable[[AppConfig], TTSBackend] | None,
    transcriber_fn: Callable[[Path, AppConfig], list[Segment]] | None,
) -> tuple[Path, Path, list[TranslatedSegment]]:
    manifest = TaskManifest.load(workdir / "manifest.json")
    segments = (transcriber_fn or transcribe)(source, config)
    manifest.mark("transcribed", workdir / "transcript.json")
    translator = (translator_factory or _default_translator)(config)
    translated = translate_segments(segments, translator)  # type: ignore[arg-type]
    manifest.mark("translated", workdir / "translated.json")
    tts = (tts_factory or build_tts_backend)(config)
    tts_dir = workdir / "tts"
    fitted_dir = workdir / "fitted"
    tts_dir.mkdir(parents=True, exist_ok=True)
    fitted_dir.mkdir(parents=True, exist_ok=True)
    fitted_paths: list[Path] = []
    for item in translated:
        raw = tts_dir / f"{item.id}.wav"
        fitted = fitted_dir / f"{item.id}.wav"
        tts.synthesize(item.text, raw)
        fit_audio_to_window(raw, item.start, item.end, fitted)
        fitted_paths.append(fitted)
    audio_path = workdir / "chinese.wav"
    assemble_audio(translated, fitted_paths, audio_path)
    subtitle_path = workdir / "chinese.srt"
    write_srt(translated, subtitle_path)
    manifest.mark("tts", audio_path)
    manifest.mark("assembled", audio_path)
    return audio_path, subtitle_path, translated


def run_audio_only(
    url: str,
    config: AppConfig,
    *,
    workdir: Path | None = None,
    translator_factory: Callable[[AppConfig], object] | None = None,
    tts_factory: Callable[[AppConfig], TTSBackend] | None = None,
    transcriber_fn: Callable[[Path, AppConfig], list[Segment]] | None = None,
) -> OutputBundle:
    task_dir = _task_dir(config, url, "audio-only", workdir)
    source = download_audio(url, task_dir)
    audio, subtitle, _ = _process_audio(
        source,
        config,
        task_dir,
        translator_factory=translator_factory,
        tts_factory=tts_factory,
        transcriber_fn=transcriber_fn,
    )
    return OutputBundle("audio-only", task_dir, None, audio, subtitle)


def run_video(
    url: str,
    config: AppConfig,
    *,
    workdir: Path | None = None,
    translator_factory: Callable[[AppConfig], object] | None = None,
    tts_factory: Callable[[AppConfig], TTSBackend] | None = None,
    transcriber_fn: Callable[[Path, AppConfig], list[Segment]] | None = None,
) -> OutputBundle:
    task_dir = _task_dir(config, url, "video", workdir)
    source = download_video(url, task_dir)
    original = _preserve_original(source, task_dir)
    audio, subtitle, _ = _process_audio(
        original,
        config,
        task_dir,
        translator_factory=translator_factory,
        tts_factory=tts_factory,
        transcriber_fn=transcriber_fn,
    )
    task_output = task_dir / "chinese-dubbed.mp4"
    mux_video(original, audio, task_output)
    published = _publish_video(task_output, config, task_dir)
    return OutputBundle("video", task_dir, published, audio, subtitle, original_path=original)


def run_sidecar(
    url: str,
    config: AppConfig,
    *,
    workdir: Path | None = None,
    launch: bool = False,
    translator_factory: Callable[[AppConfig], object] | None = None,
    tts_factory: Callable[[AppConfig], TTSBackend] | None = None,
    transcriber_fn: Callable[[Path, AppConfig], list[Segment]] | None = None,
) -> OutputBundle:
    bundle = run_audio_only(
        url,
        config,
        workdir=workdir,
        translator_factory=translator_factory,
        tts_factory=tts_factory,
        transcriber_fn=transcriber_fn,
    )
    command = build_mpv_command(url, bundle.audio_path)  # type: ignore[arg-type]
    if launch:
        launch_sidecar(url, bundle.audio_path)  # type: ignore[arg-type]
    return OutputBundle(bundle.mode, bundle.workdir, None, bundle.audio_path, bundle.subtitle_path, command)
