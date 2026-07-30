from __future__ import annotations

import argparse
import json
from dataclasses import replace

from .config import load_config
from .doctor import doctor_snapshot
from .pipeline import run_audio_only, run_sidecar, run_video


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="youtube-chinese")
    parser.add_argument("url", nargs="?", help="authorized source URL")
    parser.add_argument("--mode", choices=("video", "audio-only", "sidecar"), default="video")
    parser.add_argument("--profile", choices=("cpu", "cuda"), default=None)
    parser.add_argument("--keep-workdir", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("command", nargs="?", choices=("doctor", "translate"))
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = load_config()
    if args.command is None and args.url in {"doctor", "translate"}:
        args.command, args.url = args.url, None
    if args.command == "doctor" or not args.url:
        print(json.dumps(doctor_snapshot(config), ensure_ascii=False, indent=2))
        return 0
    if args.dry_run:
        print({"mode": args.mode, "profile": args.profile or config.device})
        return 0
    if args.profile == "cpu":
        config = replace(config, device="cpu", whisper_model="small", whisper_compute_type="int8")
    elif args.profile == "cuda":
        config = replace(config, device="cuda", whisper_model="large-v3-turbo", whisper_compute_type="int8_float16")
    if args.mode == "video":
        bundle = run_video(args.url, config)
    elif args.mode == "audio-only":
        bundle = run_audio_only(args.url, config)
    else:
        bundle = run_sidecar(args.url, config, launch=True)
    print(
        json.dumps(
            {
                "mode": bundle.mode,
                "workdir": str(bundle.workdir),
                "original": str(bundle.original_path) if bundle.original_path else None,
                "video": str(bundle.video_path) if bundle.video_path else None,
                "audio": str(bundle.audio_path) if bundle.audio_path else None,
                "subtitle": str(bundle.subtitle_path) if bundle.subtitle_path else None,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
