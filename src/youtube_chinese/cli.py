from __future__ import annotations

import argparse

from .config import load_config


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
        print(config.redacted_dict())
        return 0
    if args.dry_run:
        print({"mode": args.mode, "profile": args.profile or config.device})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
