"""Creation of collision-safe, traceable per-URL task directories."""

from __future__ import annotations

from datetime import datetime
from hashlib import sha256
from pathlib import Path


def task_id(url: str, now: datetime | None = None) -> str:
    """Return a human-readable timestamp and stable URL hash identifier."""
    timestamp = (now or datetime.now()).strftime("%Y%m%d-%H%M%S")
    digest = sha256(url.encode("utf-8")).hexdigest()[:10]
    return f"{timestamp}-{digest}"


def create_task_dir(
    work_root: Path,
    url: str,
    mode: str,
    now: datetime | None = None,
) -> tuple[str, Path]:
    """Create a new task directory without reusing a previous task."""
    del mode  # Kept in the public seam for future mode-specific layouts.
    work_root.mkdir(parents=True, exist_ok=True)
    base = task_id(url, now)
    candidate = work_root / base
    suffix = 1
    while candidate.exists():
        suffix += 1
        candidate = work_root / f"{base}-{suffix}"
    candidate.mkdir()
    return candidate.name, candidate
