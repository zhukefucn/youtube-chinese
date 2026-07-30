from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ConfigError(ValueError):
    """Raised when required runtime configuration is unavailable."""


def _config_dir() -> Path:
    override = os.environ.get("YOUTUBE_CHINESE_CONFIG_DIR")
    if override:
        return Path(override)
    return Path.home() / ".config" / "youtube-chinese"


def _read_env_file(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip("\"'")
    return values


@dataclass(frozen=True)
class AppConfig:
    translation_base_url: str
    translation_model: str
    translation_api_key: str | None
    device: str
    whisper_model: str
    whisper_compute_type: str
    tts_backend: str
    work_root: Path
    output_root: Path
    piper_model_path: Path | None = None
    piper_executable: str | None = None

    def require_translation_key(self) -> str:
        if not self.translation_api_key:
            raise ConfigError("TRANSLATION_API_KEY is required for translation")
        return self.translation_api_key

    def redacted_dict(self) -> dict[str, object]:
        return {
            "translation_base_url": self.translation_base_url,
            "translation_model": self.translation_model,
            "translation_api_key": "***redacted***" if self.translation_api_key else None,
            "device": self.device,
            "whisper_model": self.whisper_model,
            "whisper_compute_type": self.whisper_compute_type,
            "tts_backend": self.tts_backend,
            "work_root": str(self.work_root),
            "output_root": str(self.output_root),
            "piper_model_path": str(self.piper_model_path) if self.piper_model_path else None,
        }


def load_config() -> AppConfig:
    file_values = _read_env_file(_config_dir() / ".env")

    def get(name: str, default: str | None = None) -> str | None:
        return os.environ.get(name, file_values.get(name, default))

    profile = (get("YOUTUBE_CHINESE_PROFILE", "cpu") or "cpu").lower()
    if profile not in {"cpu", "cuda"}:
        raise ConfigError("YOUTUBE_CHINESE_PROFILE must be cpu or cuda")
    device = "cuda" if profile == "cuda" else "cpu"

    return AppConfig(
        translation_base_url=get(
            "TRANSLATION_BASE_URL", "https://api.stepfun.com/step_plan/v1"
        ) or "",
        translation_model=get("TRANSLATION_MODEL", "step-3.5-flash-2603") or "",
        translation_api_key=get("TRANSLATION_API_KEY"),
        device=device,
        whisper_model=get(
            "WHISPER_MODEL", "large-v3-turbo" if device == "cuda" else "small"
        ) or "",
        whisper_compute_type=get(
            "WHISPER_COMPUTE_TYPE", "int8_float16" if device == "cuda" else "int8"
        ) or "",
        tts_backend=get("TTS_BACKEND", "piper") or "",
        work_root=Path(get("YOUTUBE_CHINESE_WORK_ROOT", "work") or "work"),
        output_root=Path(get("YOUTUBE_CHINESE_OUTPUT_ROOT", "output") or "output"),
        piper_model_path=Path(
            get("PIPER_MODEL_PATH", str(_config_dir() / "models" / "zh_CN-huayan-medium.onnx"))
            or str(_config_dir() / "models" / "zh_CN-huayan-medium.onnx")
        ),
        piper_executable=get("PIPER_EXECUTABLE"),
    )
