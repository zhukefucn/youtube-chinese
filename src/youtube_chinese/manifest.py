"""Resumable task manifest."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class TaskManifest:
    path: Path
    stages: list[str] = field(default_factory=list)
    artifacts: dict[str, str] = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path) -> "TaskManifest":
        if not path.is_file():
            return cls(path)
        data = json.loads(path.read_text(encoding="utf-8"))
        return cls(path, list(data.get("stages", [])), dict(data.get("artifacts", {})))

    def mark(self, stage: str, artifact: Path) -> None:
        if stage not in self.stages:
            self.stages.append(stage)
        self.artifacts[stage] = artifact.as_posix()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(
                {"stages": self.stages, "artifacts": self.artifacts},
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        os.replace(temporary, self.path)

    def completed(self, stage: str) -> bool:
        return stage in self.stages and stage in self.artifacts
