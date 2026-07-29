# YouTube Chinese MCP Server and Skill Design

## Goal

Expose the existing local YouTube Chinese dubbing pipeline both as an MCP Server for agent platforms and as a Codex Skill for guided human/agent workflows, without moving media, transcription, TTS, or API secrets into the integration layer.

## Architecture

The current `youtube_chinese.pipeline` remains the single execution core. A thin `mcp_server.py` adapter exposes doctor and dubbing tools over MCP stdio; it validates explicit authorization, selects CPU/CUDA configuration, invokes the existing synchronous pipeline, and returns structured artifact/stream results. The MCP sidecar tool generates a command but does not launch a GUI implicitly.

The repository also ships `skills/youtube-chinese-dubbing/SKILL.md`. The Skill describes the authorization gate, dependency doctor check, mode selection, MCP/CLI fallback, safe secret handling, and result reporting. It contains no API key and does not duplicate pipeline logic.

## MCP tools

- `youtube_chinese_doctor(profile)` returns redacted runtime diagnostics.
- `youtube_chinese_dub(url, mode, profile, authorized, work_root, whisper_model)` runs one authorized mode and returns paths, stream checks, and the sidecar command when applicable.

`authorized` is mandatory and must be true. `sidecar` always uses `launch=False` through MCP so a caller explicitly controls GUI process creation. Exceptions are converted to concise tool errors without including secrets.

## Packaging

The `mcp` Python SDK is an optional dependency named `mcp`. The project adds a `youtube-chinese-mcp` console entry point. Existing CPU/CUDA installs and the CLI remain unchanged when the optional MCP extra is not installed.

## Testing and safety

- Unit-test tool dispatch with mocked pipeline functions; tests must prove authorization rejection, redacted doctor output, all three mode result shapes, and sidecar non-launch behavior.
- Validate the Skill with the official `quick_validate.py` script.
- Run the full existing test suite and compile check.
- Search the committed tree to prove the previously configured API key is absent.
- Do not publish `.env`, `work/`, model files, or generated media.
