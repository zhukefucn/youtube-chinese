# YouTube Chinese MCP Server and Skill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Add a safe MCP Server adapter and a reusable Codex Skill around the existing YouTube Chinese pipeline, then test and publish both.

**Architecture:** Keep `src/youtube_chinese/pipeline.py` as the execution core. Add a thin FastMCP stdio adapter with two tools and a repository Skill that guides authorization, configuration, mode choice, and reporting. Package MCP dependencies as optional so the existing CLI remains lightweight.

**Tech Stack:** Python 3.11+, existing pipeline, `mcp` Python SDK/FastMCP, pytest, Codex Skill YAML frontmatter.

## Global Constraints

- Explicit authorization is required before any URL processing.
- API keys are read from existing local configuration and never returned by MCP or committed.
- MCP sidecar mode must generate a command without launching a GUI implicitly.
- Existing CPU/CUDA dependency pins and all existing tests must remain passing.

---

### Task 1: Add MCP dependency and adapter contract

**Files:**
- Modify: `pyproject.toml`
- Create: `src/youtube_chinese/mcp_server.py`
- Test: `tests/test_mcp_server.py`

**Interfaces:**
- `youtube_chinese_doctor(profile: str = "cpu") -> dict`
- `youtube_chinese_dub(url: str, mode: str, profile: str, authorized: bool, work_root: str | None, whisper_model: str | None) -> dict`
- `main() -> None` runs FastMCP over stdio.

- [ ] Write tests for rejected authorization, redacted doctor output, and mocked audio/video/sidecar result shapes.
- [ ] Run `pytest tests/test_mcp_server.py -q` and confirm the new imports fail before implementation.
- [ ] Implement the adapter with `FastMCP`, dataclass profile replacement, artifact checks, and no implicit sidecar launch.
- [ ] Add optional dependency `mcp` and console entry point `youtube-chinese-mcp`.
- [ ] Run the focused tests and commit.

### Task 2: Create and validate the repository Skill

**Files:**
- Create: `skills/youtube-chinese-dubbing/SKILL.md`
- Create: `skills/youtube-chinese-dubbing/agents/openai.yaml`

**Interfaces:**
- Skill trigger description covers Chinese dubbing, YouTube URL, `video`, `audio-only`, `sidecar`, MCP, and local CPU/CUDA execution.

- [ ] Initialize the Skill directory with the official `init_skill.py` or create the exact required structure if repository placement makes initialization unsuitable.
- [ ] Write imperative instructions for authorization, doctor, secret-safe execution, MCP/CLI fallback, and result reporting.
- [ ] Generate/validate `agents/openai.yaml` metadata.
- [ ] Run `quick_validate.py skills/youtube-chinese-dubbing` and commit.

### Task 3: Integration verification and publishing

**Files:**
- Modify: `README.md`
- Modify: `docs/design.md`
- Modify: `docs/cpu-test-report.md`

- [ ] Document MCP installation, stdio configuration, tool examples, and Skill installation path without embedding secrets.
- [ ] Run full pytest, compileall, Skill validation, and secret grep.
- [ ] Inspect git status and commit all changes.
- [ ] Push the branch to `origin` and report the commit/remote result.
