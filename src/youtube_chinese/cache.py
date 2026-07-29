"""Atomic on-disk cache for translation and synthesized audio artifacts."""

from __future__ import annotations

import os
from pathlib import Path


class Cache:
    def __init__(self, root: Path):
        self.root = root

    def _path(self, namespace: str, key: str) -> Path:
        safe_namespace = namespace.replace("/", "_").replace("\\", "_")
        safe_key = key.replace("/", "_").replace("\\", "_")
        return self.root / safe_namespace / safe_key

    def get(self, namespace: str, key: str) -> bytes | None:
        path = self._path(namespace, key)
        return path.read_bytes() if path.is_file() else None

    def put(self, namespace: str, key: str, value: bytes) -> None:
        path = self._path(namespace, key)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".tmp")
        temporary.write_bytes(value)
        os.replace(temporary, path)
