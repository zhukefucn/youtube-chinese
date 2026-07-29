---
name: youtube-chinese-dubbing
description: Run the local YouTube Chinese dubbing pipeline for an explicitly authorized URL, supporting video, audio-only, and sidecar modes with CPU or CUDA profiles. Use when a user asks to translate, dub, narrate, or play a YouTube video with locally generated Chinese audio.
---

# YouTube Chinese Dubbing

Use this skill to operate the `zhukefucn/youtube-chinese` pipeline. Transcription and TTS remain local; translation uses the configured StepFun-compatible API. Never reveal, copy, or place the API key in messages, command arguments, logs, or repository files.

## Authorization gate

Before processing any URL, require the user to explicitly confirm that they own or are authorized to process it. Do not infer authorization from a public URL. If authorization is absent, ask for it and stop.

## Workflow

1. Check the local runtime before downloading media:

   ```powershell
   youtube-chinese doctor --profile cpu
   ```

   For CUDA, use `--profile cuda` and verify the doctor output shows the expected GPU. Confirm the Piper model exists and the StepFun key is configured locally; never print the `.env` contents.

2. Choose exactly one mode:

   - `video`: save a Chinese-dubbed MP4 with the original audio removed.
   - `audio-only`: save only Chinese WAV and SRT; do not save a video.
   - `sidecar`: generate Chinese WAV/SRT and play the remote video through mpv with the WAV as `--audio-file`. Do not launch a GUI implicitly from an MCP call; ask before launching it.

3. Prefer the MCP Server when installed. Call `youtube_chinese_dub` with `authorized=true`, the requested mode/profile, and an optional work root. Otherwise use the CLI:

   ```powershell
   youtube-chinese "$URL" --mode audio-only --profile cpu
   ```

4. Report only the mode, work directory, artifact paths, stream checks, and errors. For `video`, require one video stream, one audio stream, and `no_original_audio=true`. For `audio-only` and `sidecar`, verify no MP4 was created in the mode work directory.

5. If a job fails, preserve its manifest/work directory, report the failed stage and safe error message, and recommend `--resume` or a new work directory. Never retry an unconfirmed URL.

## MCP tools

- `youtube_chinese_doctor(profile)`: return redacted diagnostics.
- `youtube_chinese_dub(url, mode, profile, authorized, work_root, whisper_model)`: run one authorized job and return structured artifacts. MCP sidecar calls return a command and do not launch mpv automatically.

## Safety rules

- Do not process a URL without explicit authorization.
- Do not download or save video in `audio-only` or `sidecar` mode.
- Do not claim a video is dubbed until its streams have been inspected.
- Do not send API keys through MCP arguments or include them in output.
- Keep generated media, models, caches, and `.env` outside Git.
