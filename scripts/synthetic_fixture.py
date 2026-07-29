"""Create a tiny local video/audio fixture for CPU pipeline tests."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


def _command(name: str) -> list[str]:
    path = shutil.which(name)
    if not path:
        raise SystemExit(f"{name} is required")
    return ["cmd.exe", "/d", "/c", path] if path.lower().endswith((".cmd", ".bat")) else [path]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    video = args.output / "source.mp4"
    subprocess.run(
        [
            *_command("ffmpeg"), "-y", "-loglevel", "error",
            "-f", "lavfi", "-i", "color=c=navy:s=640x360:d=3",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
            "-shortest", "-c:v", "libx264", "-c:a", "aac", str(video),
        ],
        check=True,
    )
    print(video)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
