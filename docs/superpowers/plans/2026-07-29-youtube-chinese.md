# YouTube Chinese 配音工具 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and verify a personal-use Python CLI that converts an authorized YouTube URL into Chinese-dubbed video, audio-only output, or an mpv sidecar playback session.

**Architecture:** Keep the pipeline independent from `claude-video`: use yt-dlp/ffmpeg for media acquisition, local faster-whisper for timestamped transcription, a StepFun OpenAI-compatible client for translation, and pluggable local TTS backends. A task manifest and cache make translation/TTS resumable. The three modes share one pipeline and differ only at acquisition/output/playback boundaries.

**Tech Stack:** Python 3.11+, `pytest`, `yt-dlp`, FFmpeg/ffprobe, `faster-whisper`, MeloTTS, OpenAI Python SDK (StepFun-compatible), mpv, optional CUDA/CTranslate2.

## Global Constraints

- Translation base URL is `https://api.stepfun.com/step_plan/v1`; default model is `step-3.5-flash-2603`.
- The API key is read from `%USERPROFILE%\\.config\\youtube-chinese\\.env` or `TRANSLATION_API_KEY`; never commit or log it.
- `video` output must contain no original audio stream.
- `audio-only` must not create or retain a video file.
- `sidecar` must not persist a video file and must require visible mpv playback.
- CPU profile uses faster-whisper `small` INT8 and MeloTTS CPU; CUDA profile uses faster-whisper `large-v3-turbo` `int8_float16` and MeloTTS CUDA.
- No claim of real-URL or CUDA completion is allowed without recorded command output and media inspection evidence.

---

### Task 1: Project scaffold and secret-safe configuration

**Files:**
- Create: `pyproject.toml`
- Create: `.gitignore`
- Create: `src/youtube_chinese/__init__.py`
- Create: `src/youtube_chinese/config.py`
- Create: `tests/test_config.py`
- Create: `README.md`

**Interfaces:**
- `load_config() -> AppConfig`
- `AppConfig.translation_base_url`, `.translation_model`, `.translation_api_key`, `.device`, `.whisper_model`, `.tts_backend`, `.work_root`

- [ ] Write `tests/test_config.py` to assert environment values override defaults, missing API key raises `ConfigError` only when translation is requested, and rendered config never contains the key value.
- [ ] Run `python -m pytest tests/test_config.py -q`; verify failure because modules do not exist.
- [ ] Implement `.env` parsing from `%USERPROFILE%\\.config\\youtube-chinese\\.env`, environment precedence, CPU/CUDA profile defaults, and secret redaction.
- [ ] Add a console entry point `youtube-chinese = youtube_chinese.cli:main` and dependency groups for `cpu` and `cuda`.
- [ ] Run the targeted test and `python -m youtube_chinese.cli --help`; verify both pass and the secret is absent from output.
- [ ] Commit `feat: scaffold youtube chinese cli`.

### Task 2: Media acquisition and subtitle parsing

**Files:**
- Create: `src/youtube_chinese/downloader.py`
- Create: `src/youtube_chinese/subtitles.py`
- Create: `tests/test_subtitles.py`
- Create: `tests/fixtures/sample.en.vtt`

**Interfaces:**
- `download_audio(url: str, workdir: Path) -> Path`
- `download_video(url: str, workdir: Path) -> Path`
- `resolve_video_stream(url: str) -> str`
- `parse_vtt(path: Path) -> list[Segment]`
- `Segment(id: str, start: float, end: float, text: str)`

- [ ] Add VTT fixtures covering overlapping cues, HTML tags, blank cues, and timestamp normalization.
- [ ] Run `python -m pytest tests/test_subtitles.py -q`; verify the parser tests fail before implementation.
- [ ] Implement yt-dlp subprocess wrappers with explicit `bestaudio` for audio-only and `bestvideo+bestaudio` for video, never logging cookies or authorization headers.
- [ ] Implement deterministic VTT parsing and stable segment IDs based on source order and timestamps.
- [ ] Run parser tests plus `python -m youtube_chinese.cli doctor`; verify missing external binaries produce actionable messages.
- [ ] Commit `feat: add media acquisition and subtitle parsing`.

### Task 3: Local transcription and StepFun translation client

**Files:**
- Create: `src/youtube_chinese/transcriber.py`
- Create: `src/youtube_chinese/translator.py`
- Create: `tests/test_translator.py`

**Interfaces:**
- `transcribe(path: Path, config: AppConfig) -> list[Segment]`
- `translate_segments(segments: list[Segment], client: TranslationClient) -> list[TranslatedSegment]`
- `TranslationClient.translate_batch(segments: list[Segment]) -> list[TranslatedSegment]`
- `TranslatedSegment(id: str, start: float, end: float, text: str)`

- [ ] Write a fake HTTP transport test for successful JSON output, malformed segment IDs, HTTP 429 retry, and HTTP 401 immediate failure.
- [ ] Run `python -m pytest tests/test_translator.py -q`; verify failure before implementation.
- [ ] Implement OpenAI-compatible StepFun calls with a system prompt requiring one JSON object per input ID, bounded batch size, timeout, exponential backoff for 429/5xx, and redacted errors.
- [ ] Implement local faster-whisper loading by profile and keep model download/cache outside the repository.
- [ ] Run tests with a fake client and `python -m youtube_chinese.cli translate --dry-run`; verify no network call is made in dry-run.
- [ ] Commit `feat: add local transcription and stepfun translation`.

### Task 4: Translation/TTS cache and resumable task manifest

**Files:**
- Create: `src/youtube_chinese/cache.py`
- Create: `src/youtube_chinese/manifest.py`
- Create: `tests/test_resume.py`

**Interfaces:**
- `Cache.get(namespace: str, key: str) -> bytes | None`
- `Cache.put(namespace: str, key: str, value: bytes) -> None`
- `TaskManifest.load(path: Path) -> TaskManifest`
- `TaskManifest.mark(stage: str, artifact: Path) -> None`
- `TaskManifest.completed(stage: str) -> bool`

- [ ] Write tests that run a failed translation twice and assert the completed segment is served from cache without another client call.
- [ ] Run `python -m pytest tests/test_resume.py -q`; verify failure before implementation.
- [ ] Implement content-addressed cache keys from source URL, source segment text, model, prompt version, and backend version; store JSON/WAV atomically.
- [ ] Implement manifest state transitions `acquired`, `transcribed`, `translated`, `tts`, `assembled`, `verified`.
- [ ] Run the resume tests and inspect a manifest to verify no secret appears in it.
- [ ] Commit `feat: add resumable cache and task manifest`.

### Task 5: Local Chinese TTS and timeline assembly

**Files:**
- Create: `src/youtube_chinese/tts/base.py`
- Create: `src/youtube_chinese/tts/melotts.py`
- Create: `src/youtube_chinese/timeline.py`
- Create: `tests/test_timeline.py`

**Interfaces:**
- `TTSBackend.synthesize(text: str, output: Path, speed: float = 1.0) -> AudioArtifact`
- `fit_audio_to_window(audio: Path, start: float, end: float, output: Path) -> None`
- `write_srt(segments: list[TranslatedSegment], output: Path) -> None`

- [ ] Write timeline tests for padding, safe speed adjustment, zero-length segments, and SRT timestamp formatting.
- [ ] Run `python -m pytest tests/test_timeline.py -q`; verify failure before implementation.
- [ ] Implement MeloTTS CPU/CUDA device selection, per-segment WAV generation, silent padding, and a bounded speed range of 0.85–1.25.
- [ ] Reject unbounded speed changes; if text cannot fit, record a warning and use a shortened translation retry before synthesis.
- [ ] Run timeline tests with generated sine-wave fixtures, without loading a TTS model.
- [ ] Commit `feat: add local chinese tts timeline`.

### Task 6: Three output modes and mpv sidecar

**Files:**
- Create: `src/youtube_chinese/media.py`
- Create: `src/youtube_chinese/sidecar.py`
- Modify: `src/youtube_chinese/cli.py`
- Create: `tests/test_modes.py`

**Interfaces:**
- `run_video(url: str, config: AppConfig) -> OutputBundle`
- `run_audio_only(url: str, config: AppConfig) -> OutputBundle`
- `run_sidecar(url: str, config: AppConfig) -> OutputBundle`
- `verify_no_original_audio(path: Path) -> bool`
- `launch_sidecar(video_url: str, audio_path: Path) -> int`

- [ ] Create a synthetic MP4 with a known original tone and write tests that assert video output has exactly one audio stream and audio-only output has no video file.
- [ ] Run `python -m pytest tests/test_modes.py -q`; verify failure before implementation.
- [ ] Implement FFmpeg muxing with `-map 0:v:0 -map 1:a:0`, explicit codecs, metadata, and post-mux stream inspection.
- [ ] Implement audio-only output without invoking video download; write sidecar command generation using mpv `--audio-file` and visible playback.
- [ ] Add CLI options `--mode`, `--profile`, `--keep-workdir`, `--resume`, `--dry-run`, and `doctor`.
- [ ] Run mode tests and `python -m youtube_chinese.cli --help`; verify all three mode dispatchers are reachable.
- [ ] Commit `feat: implement video audio-only and sidecar modes`.

### Task 7: CPU integration verification and user documentation

**Files:**
- Create: `tests/test_integration_cpu.py`
- Modify: `README.md`
- Create: `docs/cpu-test-report.md`
- Create: `scripts/synthetic_fixture.py`

- [ ] Generate a local authorized-style fixture containing speech-like audio and a short video; run the full pipeline with a fake StepFun client and local TTS stub.
- [ ] Run `python -m pytest -q`; require all unit, mode, and integration tests to pass.
- [ ] If a user-authorized real URL is available, run all three modes once with the configured StepFun key and record outputs, media inspection, duration, and errors; otherwise mark the real-URL gate as awaiting that URL.
- [ ] Document installation, secret setup, CPU commands, output locations, cache cleanup, and authorization caveats.
- [ ] Commit `test: verify cpu pipeline and document usage`.

### Task 8: CUDA installation and verification handoff

**Files:**
- Create: `docs/cuda-rtx4060.md`
- Create: `scripts/doctor.py`
- Create: `tests/test_doctor.py`

- [ ] Write doctor tests for CPU fallback, CUDA detection, missing ffmpeg/mpv, and insufficient VRAM warnings.
- [ ] Run `python -m pytest tests/test_doctor.py -q`; verify failure before implementation.
- [ ] Implement `doctor` output showing Python, CUDA availability, faster-whisper backend, FFmpeg/ffprobe, mpv, model cache paths, and redacted translation configuration.
- [ ] Document the RTX 4060 installation, model downloads, `CUDA_VISIBLE_DEVICES`, smoke test, and required evidence commands (`nvidia-smi`, media stream inspection, and mode runs).
- [ ] Run all CPU tests again and record CUDA as pending until the user runs the handoff on the target machine.
- [ ] Commit `docs: add cuda rtx4060 verification handoff`.

## Completion audit

Before marking the goal complete, verify the repository contains all listed modules and docs, `python -m pytest -q` is green, all three modes have successful output evidence, `video` has no original audio stream, `audio-only` has no video artifact, `sidecar` starts visible mpv, secrets are absent from `git grep` and manifests, CPU evidence is recorded, and CUDA evidence is either recorded from the RTX 4060 machine or explicitly reported as the remaining external gate.

