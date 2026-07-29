"""Runtime diagnostics with secret-safe output."""

from __future__ import annotations

import importlib
import shutil
from pathlib import Path
from typing import Any

from .config import AppConfig


def _which(name: str) -> str | None:
    return shutil.which(name)


def _cuda_info() -> dict[str, Any]:
    try:
        torch = importlib.import_module("torch")
    except ImportError:
        return {"available": False, "reason": "torch is not installed"}
    available = bool(torch.cuda.is_available())
    info: dict[str, Any] = {"available": available, "torch_version": getattr(torch, "__version__", None)}
    if available:
        info["device"] = torch.cuda.get_device_name(0)
        free, total = torch.cuda.mem_get_info(0)
        info["memory_free_mb"] = round(free / 1024**2)
        info["memory_total_mb"] = round(total / 1024**2)
    return info


def _tts_info(config: AppConfig) -> dict[str, Any]:
    info: dict[str, Any] = {
        "backend": config.tts_backend,
        "piper_model": str(config.piper_model_path) if config.piper_model_path else None,
        "piper_model_exists": bool(config.piper_model_path and Path(config.piper_model_path).is_file()),
    }
    try:
        runtime = importlib.import_module("onnxruntime")
        info["onnxruntime_version"] = getattr(runtime, "__version__", None)
    except Exception as exc:  # optional runtime diagnostics must never hide other checks
        info["onnxruntime_error"] = type(exc).__name__
    return info


def doctor_snapshot(config: AppConfig) -> dict[str, Any]:
    return {
        "translation": {
            "base_url": config.translation_base_url,
            "model": config.translation_model,
            "api_key": "***redacted***" if config.translation_api_key else None,
        },
        "profile": {
            "device": config.device,
            "whisper_model": config.whisper_model,
            "whisper_compute_type": config.whisper_compute_type,
            "tts_backend": config.tts_backend,
        },
        "tts": _tts_info(config),
        "binaries": {name: _which(name) for name in ("ffmpeg", "ffprobe", "yt-dlp", "mpv")},
        "cuda": _cuda_info(),
    }
