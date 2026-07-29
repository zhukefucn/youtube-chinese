import json

import pytest

from youtube_chinese.subtitles import Segment
from youtube_chinese.translator import (
    TranslationClient,
    TranslationError,
    TranslationHTTPError,
    translate_segments,
)


def test_translation_returns_matching_segment_ids():
    calls = []

    def transport(payload, _headers):
        calls.append(payload)
        return {
            "choices": [
                {
                    "message": {
                        "content": json.dumps(
                            {"segments": [{"id": "seg-0001", "text": "你好"}]}
                        )
                    }
                }
            ]
        }

    client = TranslationClient("https://example.test/v1", "model", "key", transport)
    result = translate_segments([Segment("seg-0001", 0, 1, "Hello")], client)

    assert result[0].text == "你好"
    assert calls[0]["model"] == "model"


def test_translation_retries_rate_limit():
    attempts = 0

    def transport(_payload, _headers):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise TranslationHTTPError(429, "rate limited")
        return {"choices": [{"message": {"content": '{"segments":[{"id":"seg-0001","text":"你好"}]}'}}]}

    client = TranslationClient("https://example.test/v1", "model", "key", transport, sleep=lambda _: None)
    result = translate_segments([Segment("seg-0001", 0, 1, "Hello")], client)

    assert result[0].text == "你好"
    assert attempts == 2


def test_translation_rejects_unknown_segment_id():
    def transport(_payload, _headers):
        return {"choices": [{"message": {"content": '{"segments":[{"id":"bad","text":"你好"}]}'}}]}

    client = TranslationClient("https://example.test/v1", "model", "key", transport)

    with pytest.raises(TranslationError, match="segment IDs"):
        translate_segments([Segment("seg-0001", 0, 1, "Hello")], client)


def test_translation_fails_without_key():
    with pytest.raises(TranslationError, match="API key"):
        TranslationClient("https://example.test/v1", "model", "", lambda *_: {})


def test_translate_segments_batches_long_transcripts():
    calls = []

    def transport(payload, _headers):
        rows = json.loads(payload["messages"][1]["content"])
        calls.append(rows)
        return {
            "choices": [{"message": {"content": json.dumps({
                "segments": [{"id": row["id"], "text": "中文"} for row in rows]
            })}}]
        }

    client = TranslationClient("https://example.test/v1", "model", "key", transport)
    segments = [Segment(f"seg-{i:04d}", i, i + 1, "Hello") for i in range(31)]

    result = translate_segments(segments, client, batch_size=30)

    assert len(result) == 31
    assert [len(batch) for batch in calls] == [30, 1]
