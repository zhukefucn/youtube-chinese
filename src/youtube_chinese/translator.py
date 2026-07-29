"""StepFun-compatible translation client with validation and bounded retries."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from .subtitles import Segment


class TranslationError(RuntimeError):
    """Raised when a translation response cannot be trusted."""


class TranslationHTTPError(TranslationError):
    def __init__(self, status: int, message: str):
        super().__init__(f"translation HTTP {status}: {message}")
        self.status = status


@dataclass(frozen=True)
class TranslatedSegment:
    id: str
    start: float
    end: float
    text: str


Transport = Callable[[dict, dict[str, str]], dict]


def _default_transport(payload: dict, headers: dict[str, str], url: str) -> dict:
    request = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={**headers, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise TranslationHTTPError(exc.code, body[:400]) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise TranslationError(f"translation network error: {exc}") from exc


class TranslationClient:
    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str,
        transport: Transport | None = None,
        *,
        max_retries: int = 2,
        sleep: Callable[[float], None] = time.sleep,
    ):
        if not api_key:
            raise TranslationError("translation API key is required")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self._transport = transport
        self.max_retries = max_retries
        self._sleep = sleep

    def _call(self, payload: dict) -> dict:
        headers = {"Authorization": f"Bearer {self.api_key}"}
        for attempt in range(self.max_retries + 1):
            try:
                if self._transport is not None:
                    return self._transport(payload, headers)
                return _default_transport(
                    payload, headers, f"{self.base_url}/chat/completions"
                )
            except TranslationHTTPError as exc:
                if exc.status < 500 and exc.status != 429:
                    raise
                if attempt >= self.max_retries:
                    raise
                self._sleep(2**attempt)
        raise AssertionError("unreachable")

    def translate_batch(self, segments: Sequence[Segment]) -> list[TranslatedSegment]:
        if not segments:
            return []
        source = [{"id": item.id, "text": item.text} for item in segments]
        payload = {
            "model": self.model,
            "temperature": 0,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Translate each source segment into natural concise Mandarin for dubbing. "
                        "Preserve IDs exactly. Return JSON only: "
                        '{"segments":[{"id":"...","text":"..."}]}.'
                    ),
                },
                {"role": "user", "content": json.dumps(source, ensure_ascii=False)},
            ],
        }
        response = self._call(payload)
        try:
            content = response["choices"][0]["message"]["content"]
            if not isinstance(content, str):
                raise TypeError("content is not a string")
            content = content.strip()
            if content.startswith("```"):
                content = content.split("\n", 1)[1].rsplit("```", 1)[0].strip()
            data = json.loads(content)
            rows = data["segments"]
        except (KeyError, IndexError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise TranslationError("translation response is not valid JSON") from exc

        expected = {item.id: item for item in segments}
        received: dict[str, str] = {}
        for row in rows:
            if not isinstance(row, dict) or not isinstance(row.get("id"), str):
                raise TranslationError("translation response contains an invalid segment")
            if row["id"] in received or not isinstance(row.get("text"), str) or not row["text"].strip():
                raise TranslationError("translation response contains an invalid segment")
            received[row["id"]] = row["text"].strip()
        if set(received) != set(expected):
            raise TranslationError("translation response segment IDs do not match request")
        return [
            TranslatedSegment(item.id, item.start, item.end, received[item.id])
            for item in segments
        ]


def translate_segments(
    segments: Sequence[Segment], client: TranslationClient, *, batch_size: int = 30
) -> list[TranslatedSegment]:
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    translated: list[TranslatedSegment] = []
    for start in range(0, len(segments), batch_size):
        translated.extend(client.translate_batch(segments[start : start + batch_size]))
    return translated
