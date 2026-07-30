from datetime import datetime
from hashlib import sha256

from youtube_chinese.tasks import create_task_dir, task_id


def test_task_id_contains_timestamp_and_url_hash():
    url = "https://example.test/video"
    now = datetime(2026, 7, 30, 15, 4, 5)

    result = task_id(url, now)

    assert result == f"20260730-150405-{sha256(url.encode()).hexdigest()[:10]}"


def test_create_task_dir_does_not_reuse_existing_directory(tmp_path):
    now = datetime(2026, 7, 30, 15, 4, 5)
    url = "https://example.test/video"

    first_id, first = create_task_dir(tmp_path, url, "video", now)
    second_id, second = create_task_dir(tmp_path, url, "video", now)

    assert first_id != second_id
    assert first.is_dir()
    assert second.is_dir()
    assert second.name.endswith("-2")

