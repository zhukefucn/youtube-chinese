import json
from pathlib import Path

from youtube_chinese.cache import Cache
from youtube_chinese.manifest import TaskManifest


def test_cache_round_trip(tmp_path):
    cache = Cache(tmp_path / "cache")

    payload = '{"text":"你好"}'.encode("utf-8")
    cache.put("translation", "abc", payload)

    assert cache.get("translation", "abc") == payload
    assert cache.get("translation", "missing") is None


def test_manifest_records_completed_stage_atomically(tmp_path):
    path = tmp_path / "manifest.json"
    manifest = TaskManifest.load(path)

    manifest.mark("translated", Path("work/translated.json"))
    restored = TaskManifest.load(path)

    assert restored.completed("translated")
    assert restored.artifacts["translated"] == "work/translated.json"
    json.loads(path.read_text(encoding="utf-8"))
