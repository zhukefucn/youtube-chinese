"""Piper command-line backend for fully local neural Chinese speech."""

from __future__ import annotations

import shutil
import subprocess
import sys
import wave
from pathlib import Path

from .base import AudioArtifact, TTSBackend


class PiperTTSBackend(TTSBackend):
    def __init__(self, model_path: Path, *, executable: str | None = None):
        self.model_path = Path(model_path)
        self.executable = executable or shutil.which("piper")
        if not self.executable:
            venv_piper = Path(sys.executable).with_name("piper.exe")
            if venv_piper.is_file():
                self.executable = str(venv_piper)
        if not self.executable:
            raise RuntimeError("piper is required; install it with pip install piper-tts")
        if not self.model_path.is_file():
            raise RuntimeError(f"Piper voice model not found: {self.model_path}")

    def synthesize(self, text: str, output: Path, speed: float = 1.0) -> AudioArtifact:
        if not text.strip():
            raise ValueError("TTS text cannot be empty")
        if not 0.5 <= speed <= 2.0:
            raise ValueError("TTS speed must be between 0.5 and 2.0")
        output.parent.mkdir(parents=True, exist_ok=True)
        command = [
            self.executable,
            "--model",
            str(self.model_path),
            "--output_file",
            str(output),
        ]
        if speed != 1.0:
            command.extend(["--length_scale", f"{1.0 / speed:.4f}"])
        try:
            subprocess.run(
                command,
                input=text + "\n",
                text=True,
                check=True,
                capture_output=True,
            )
        except FileNotFoundError as exc:
            raise RuntimeError("piper executable could not be started") from exc
        except subprocess.CalledProcessError as exc:
            detail = (exc.stderr or exc.stdout or "piper synthesis failed").strip()
            raise RuntimeError(detail[-1000:]) from exc
        if not output.is_file():
            raise RuntimeError("piper reported success but created no WAV output")
        with wave.open(str(output), "rb") as handle:
            duration = handle.getnframes() / handle.getframerate()
        return AudioArtifact(output, duration)
