"""Run the authorized-video CPU/CUDA acceptance pass for all three modes.

This script deliberately never prints configuration secrets. It requires an
explicit confirmation flag so a URL is not accidentally processed without the
operator confirming the rights to use it.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import replace
from pathlib import Path

from youtube_chinese.config import load_config
from youtube_chinese.media import inspect_streams, verify_no_original_audio
from youtube_chinese.pipeline import run_audio_only, run_sidecar, run_video


def _check_bundle(mode: str, bundle) -> dict[str, object]:
    if bundle.audio_path is None or not bundle.audio_path.is_file():
        raise RuntimeError(f"{mode}: Chinese audio was not created")
    if bundle.subtitle_path is None or not bundle.subtitle_path.is_file():
        raise RuntimeError(f"{mode}: Chinese subtitles were not created")
    result: dict[str, object] = {"mode": mode, "workdir": str(bundle.workdir), "audio": str(bundle.audio_path), "subtitle": str(bundle.subtitle_path)}
    if mode == "audio-only":
        if list(bundle.workdir.glob("*.mp4")):
            raise RuntimeError("audio-only: an MP4 was unexpectedly created")
        result["video"] = None
    elif mode == "video":
        if bundle.video_path is None or not bundle.video_path.is_file():
            raise RuntimeError("video: dubbed MP4 was not created")
        streams = inspect_streams(bundle.video_path)
        if not verify_no_original_audio(bundle.video_path):
            raise RuntimeError(f"video: unexpected streams {streams}")
        result["video"] = str(bundle.video_path)
        result["streams"] = streams
        result["no_original_audio"] = True
    else:
        result["video"] = None
        result["sidecar_command"] = bundle.sidecar_command
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="authorized YouTube URL")
    parser.add_argument("--confirm-authorized", action="store_true", required=True)
    parser.add_argument("--profile", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--whisper-model", default=None, help="override the profile Whisper model for this run")
    parser.add_argument("--mode", choices=("video", "audio-only", "sidecar", "all"), default="all")
    parser.add_argument("--work-root", type=Path, default=None)
    parser.add_argument("--launch-sidecar", action="store_true")
    args = parser.parse_args(argv)

    config = load_config()
    if args.profile == "cpu":
        config = replace(config, device="cpu", whisper_model="small", whisper_compute_type="int8")
    else:
        config = replace(config, device="cuda", whisper_model="large-v3-turbo", whisper_compute_type="int8_float16")
    if args.whisper_model:
        config = replace(config, whisper_model=args.whisper_model)
    config.require_translation_key()
    if config.tts_backend == "piper" and (
        config.piper_model_path is None or not config.piper_model_path.is_file()
    ):
        raise RuntimeError("PIPER_MODEL_PATH does not point to an existing local voice model")
    root = args.work_root or (config.work_root / "real-e2e")
    modes = ("video", "audio-only", "sidecar") if args.mode == "all" else (args.mode,)
    results = []
    for mode in modes:
        workdir = root / mode
        if mode == "video":
            bundle = run_video(args.url, config, workdir=workdir)
        elif mode == "audio-only":
            bundle = run_audio_only(args.url, config, workdir=workdir)
        else:
            bundle = run_sidecar(args.url, config, workdir=workdir, launch=args.launch_sidecar)
        results.append(_check_bundle(mode, bundle))
    print(json.dumps({"profile": args.profile, "results": results}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
