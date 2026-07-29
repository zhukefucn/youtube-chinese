"""Subtitle parsing primitives."""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Segment:
    id: str
    start: float
    end: float
    text: str


_TIMESTAMP = re.compile(
    r"^(?P<hours>\d{2,}):(?P<minutes>[0-5]\d):(?P<seconds>[0-5]\d)(?:\.(?P<millis>\d{3}))?$"
)
_TAG = re.compile(r"<[^>]+>")


def _seconds(value: str) -> float:
    match = _TIMESTAMP.match(value.strip())
    if not match:
        raise ValueError(f"invalid VTT timestamp: {value!r}")
    parts = match.groupdict()
    return (
        int(parts["hours"]) * 3600
        + int(parts["minutes"]) * 60
        + int(parts["seconds"])
        + int(parts["millis"] or 0) / 1000
    )


def _clean_text(lines: list[str]) -> str:
    text = " ".join(line.strip() for line in lines if line.strip())
    return re.sub(r"\s+", " ", html.unescape(_TAG.sub("", text))).strip()


def parse_vtt(path: Path) -> list[Segment]:
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    segments: list[Segment] = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line or line == "WEBVTT" or line.startswith(("NOTE", "STYLE", "REGION")):
            index += 1
            continue
        if "-->" not in line:
            index += 1
            continue
        left, right = (part.strip() for part in line.split("-->", 1))
        end_token = right.split(maxsplit=1)[0]
        start, end = _seconds(left), _seconds(end_token)
        index += 1
        text_lines: list[str] = []
        while index < len(lines) and lines[index].strip():
            text_lines.append(lines[index])
            index += 1
        text = _clean_text(text_lines)
        if end > start and text:
            segments.append(
                Segment(
                    id=f"seg-{len(segments) + 1:04d}",
                    start=start,
                    end=end,
                    text=text,
                )
            )
    return segments
