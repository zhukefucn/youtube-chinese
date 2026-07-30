# YouTube Chinese v1.0 Productization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Make the default command `youtube-chinese "URL"` create an isolated, traceable Chinese-dubbed MP4 while retaining the original video and publishing the result to `output/`.

**Architecture:** Add a small task-layout module that derives a timestamped, URL-hashed task ID and creates per-task work directories. Extend configuration with an output root. The pipeline copies the downloaded source to `original.mp4`, performs the existing transcription/translation/TTS flow, writes the task-local dubbed MP4, and copies it to the published output root. Existing explicit workdir calls, three modes, MCP, and Skill remain compatible.

**Tech Stack:** Python 3.11+, pathlib, hashlib, datetime, shutil, pytest, existing yt-dlp/FFmpeg/faster-whisper/Piper pipeline.

## Global Constraints

- The default URL command must use `video` mode and the configured CPU/CUDA profile.
- The original video must remain available as `original.mp4` in the task directory.
- The final MP4 must contain exactly one video stream and one Chinese audio stream; the original audio stream must not be mapped.
- Historical task and output directories are never deleted or overwritten.
- `audio-only` and `sidecar` must not create an MP4.
- API keys must remain outside source, manifests, logs, and command output.

---

### Task 1: Add deterministic isolated task layout

**Files:**
- Create: `src/youtube_chinese/tasks.py`
- Modify: `src/youtube_chinese/config.py`
- Modify: `tests/test_config.py`
- Create: `tests/test_tasks.py`

**Interfaces:**
- `task_id(url: str, now: datetime | None = None) -> str`
- `create_task_dir(work_root: Path, url: str, mode: str, now: datetime | None = None) -> tuple[str, Path]`
- `AppConfig.output_root: Path`

- [ ] **Step 1: Write failing tests** for stable URL hash suffix, timestamped task directory creation, distinct repeated task IDs, and `YOUTUBE_CHINESE_OUTPUT_ROOT` loading.
- [ ] **Step 2: Run targeted tests** with `pytest tests/test_tasks.py tests/test_config.py -q`; expect failures for missing module/field.
- [ ] **Step 3: Implement** task ID generation using local timestamp plus first 10 hex characters of SHA-256(URL), and create `work_root/<task-id>` without reusing an existing directory.
- [ ] **Step 4: Run targeted tests** and confirm all pass.
- [ ] **Step 5: Commit** `feat: add isolated v1 task layout`.

### Task 2: Productize video pipeline and published output

**Files:**
- Modify: `src/youtube_chinese/pipeline.py`
- Modify: `tests/test_pipeline.py`
- Create: `tests/test_video_productization.py`

**Interfaces:**
- Extend `OutputBundle` with `original_path: Path | None = None`.
- `run_video(url, config, workdir=None, ...)` creates an isolated task when `workdir` is omitted, keeps `original.mp4`, writes task-local `chinese-dubbed.mp4`, copies it to `config.output_root`, and returns the published path plus original path.
- `run_audio_only` and `run_sidecar` use isolated task directories when `workdir` is omitted and return no video path.

- [ ] **Step 1: Write failing tests** that run `run_video` with fake downloader/transcriber/translator/TTS/mux seams, assert `original.mp4`, task-local MP4, published MP4, and `original_path`; run two jobs and assert distinct directories/files.
- [ ] **Step 2: Run the targeted tests**; expect failures because current video workdir is fixed and no publish step exists.
- [ ] **Step 3: Implement** task directory resolution, source preservation via `shutil.copy2`, output publication with a collision-safe filename, and bundle metadata without changing the media mux mapping.
- [ ] **Step 4: Add regression assertions** that audio-only and sidecar still have no MP4 and that explicit `workdir` remains honored for existing tests/MCP.
- [ ] **Step 5: Run `pytest tests/test_video_productization.py tests/test_pipeline.py tests/test_mcp_server.py -q` and confirm pass.
- [ ] **Step 6: Commit** `feat: productize isolated dubbed video output`.

### Task 3: Update CLI, MCP response, package version, and ignore rules

**Files:**
- Modify: `src/youtube_chinese/cli.py`
- Modify: `src/youtube_chinese/mcp_server.py`
- Modify: `pyproject.toml`
- Modify: `.gitignore`
- Modify: `tests/test_config.py`
- Modify: `tests/test_mcp_server.py`

**Interfaces:**
- A URL with no `--mode` remains the default video workflow.
- CLI JSON includes `original`, `video`, `audio`, `subtitle`, and `workdir` paths.
- MCP video result includes the original path and published video path while preserving existing authorization and sidecar behavior.
- Package version becomes `1.0.0`.

- [ ] **Step 1: Write failing tests** for default CLI video dispatch and redacted structured output containing original/published paths; update MCP result-shape tests.
- [ ] **Step 2: Run targeted tests** and confirm failures.
- [ ] **Step 3: Implement** response serialization, MCP metadata propagation, version bump, and `work/` plus `output/` ignore rules without ignoring documentation or test fixtures.
- [ ] **Step 4: Run `pytest tests/test_config.py tests/test_mcp_server.py -q` and confirm pass.
- [ ] **Step 5: Commit** `feat: expose v1 product output metadata`.

### Task 4: Write formal v1.0 usage and acceptance documentation

**Files:**
- Create: `docs/v1.0-使用说明.md`
- Modify: `README.md`
- Create: `docs/v1.0-验收报告.md`

**Interfaces:**
- Documentation must show one-command URL-to-MP4 usage, CPU/CUDA configuration, output directory layout, resume/retry guidance, all three modes, MCP/Skill use, authorization requirements, and troubleshooting.

- [ ] **Step 1: Write the usage guide** with the default command first and exact Windows PowerShell examples.
- [ ] **Step 2: Write the acceptance report template** with commands and evidence fields for CPU/CUDA, stream inspection, task isolation, and secret scanning.
- [ ] **Step 3: Update README** to point to the guide and describe the v1 default.
- [ ] **Step 4: Run link/path checks and inspect docs for secrets; commit** `docs: publish v1.0 usage and acceptance guide`.

### Task 5: Full verification and release tag preparation

**Files:**
- No new source files; inspect all changed files and generated artifacts.

- [ ] **Step 1: Run `python -m pytest -q` and `python -m compileall -q src tests`.
- [ ] **Step 2: Run CLI smoke checks**: `youtube-chinese doctor`, `youtube-chinese --dry-run`, and default URL parsing without network.
- [ ] **Step 3: Run the existing local synthetic media acceptance tests** and verify one-video/one-audio output and no original audio.
- [ ] **Step 4: Run `git grep` for the translation API key pattern and verify no secret is tracked.
- [ ] **Step 5: Review `git diff --check`, `git status`, and the final changelog/version metadata.
- [ ] **Step 6: Commit** `chore: finalize youtube-chinese v1.0` and report exact verification evidence.
