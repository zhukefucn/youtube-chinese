"""MCP adapter for the authorized YouTube Chinese dubbing pipeline."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from .config import load_config
from .doctor import doctor_snapshot
from .media import inspect_streams, verify_no_original_audio
from .pipeline import run_audio_only, run_sidecar, run_video
from .sidecar import launch_sidecar


mcp = FastMCP(
    "youtube-chinese",
    instructions=(
        "Run local Chinese dubbing only for URLs the caller explicitly confirms it is authorized to process. "
        "Never expose configuration secrets."
    ),
)


def _profile_config(profile: str, whisper_model: str | None = None):
    if profile not in {"cpu", "cuda"}:
        raise ValueError("profile must be cpu or cuda")
    config = load_config()
    if profile == "cpu":
        config = replace(config, device="cpu", whisper_model="small", whisper_compute_type="int8")
    else:
        config = replace(config, device="cuda", whisper_model="large-v3-turbo", whisper_compute_type="int8_float16")
    if whisper_model:
        config = replace(config, whisper_model=whisper_model)
    return config


def _bundle_result(bundle) -> dict[str, Any]:
    if bundle.audio_path is None or not bundle.audio_path.is_file():
        raise RuntimeError("Chinese audio artifact was not created")
    if bundle.subtitle_path is None or not bundle.subtitle_path.is_file():
        raise RuntimeError("Chinese subtitle artifact was not created")
    result: dict[str, Any] = {
        "mode": "sidecar" if bundle.sidecar_command else bundle.mode,
        "workdir": str(bundle.workdir),
        "audio": str(bundle.audio_path),
        "subtitle": str(bundle.subtitle_path),
        "original": str(bundle.original_path) if bundle.original_path else None,
        "video": None,
    }
    if bundle.video_path is not None:
        streams = inspect_streams(bundle.video_path)
        result["video"] = str(bundle.video_path)
        result["streams"] = streams
        result["no_original_audio"] = verify_no_original_audio(bundle.video_path)
    if bundle.sidecar_command:
        result["sidecar_command"] = bundle.sidecar_command
    return result


@mcp.tool()
def youtube_chinese_doctor(profile: str = "cpu") -> dict[str, Any]:
    """Return secret-safe local runtime diagnostics for a CPU or CUDA profile."""

    return doctor_snapshot(_profile_config(profile))


@mcp.tool()
def youtube_chinese_dub(
    url: str,
    mode: str = "audio-only",
    profile: str = "cpu",
    authorized: bool = False,
    work_root: str | None = None,
    whisper_model: str | None = None,
) -> dict[str, Any]:
    """Run one explicitly authorized local dubbing job and return its artifacts."""

    if not authorized:
        raise ValueError("authorized must be true before processing a URL")
    if mode not in {"video", "audio-only", "sidecar"}:
        raise ValueError("mode must be video, audio-only, or sidecar")
    config = _profile_config(profile, whisper_model)
    task_root = Path(work_root) if work_root else None
    if mode == "video":
        bundle = run_video(url, config, workdir=task_root)
    elif mode == "audio-only":
        bundle = run_audio_only(url, config, workdir=task_root)
    else:
        # MCP must not unexpectedly open a GUI; return the command for explicit launch.
        bundle = run_sidecar(url, config, workdir=task_root, launch=False)
    return _bundle_result(bundle)


def main() -> None:
    """Run the MCP server over stdio for desktop/agent clients."""

    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
