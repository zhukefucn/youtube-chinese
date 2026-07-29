# MCP Server and Codex Skill

## Install

```powershell
python -m pip install -e ".[cpu,mcp]"
```

Launch the stdio MCP server with:

```powershell
youtube-chinese-mcp
```

The server exposes `youtube_chinese_doctor` and `youtube_chinese_dub`. The dubbing tool requires `authorized=true`, reads the existing local configuration, and never returns the API key. In `sidecar` mode it returns an mpv command without launching a GUI.

## Skill

The Codex Skill is at `skills/youtube-chinese-dubbing/`. It enforces authorization, runs a doctor check, selects CPU/CUDA and mode, prefers MCP when available, falls back to the CLI, and reports artifact/stream checks without exposing secrets.
