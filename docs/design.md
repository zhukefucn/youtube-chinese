# YouTube Chinese 配音工具设计

## 目标

构建一个个人使用的 Python CLI：输入 YouTube URL，生成中文配音结果。转录、TTS、媒体处理在本机完成；翻译通过可配置的 StepFun OpenAI 兼容 API 完成。API 地址、模型和密钥统一配置，密钥不得进入仓库、命令输出或日志。

## 模式

### `video`

下载视频和原始音频，提取字幕或用本地 Whisper 转录，调用 StepFun 分段翻译，使用本地中文 TTS 生成音频，删除原音轨后将中文音频封装为 MP4。输出 MP4、中文 SRT 和任务清单。

### `audio-only`

只获取原始音频或字幕，不获取视频流。完成同样的转录、翻译和 TTS，输出中文 WAV/M4A、中文 SRT、翻译文本和任务清单。该模式不创建视频文件。

### `sidecar`

只获取原始音频用于处理；原视频由 mpv 通过 URL 播放，不保存视频文件；生成的中文音频作为外部音轨播放。若 mpv 不可用，命令应明确失败并给出安装提示。该模式面向个人/已获授权的视频。

## 流水线

1. 校验 URL、配置和依赖。
2. 读取可用字幕；无可用字幕时，用本地 faster-whisper 生成带时间戳的片段。
3. 按语义和时间窗口合并片段，向 StepFun 发送带稳定 ID 的翻译请求。请求必须使用结构化 JSON，返回 ID、中文文本和可选术语备注。
4. 对翻译结果做 schema 校验、缓存和重试；同一片段不得重复计费请求。
5. 使用 TTS 逐片段生成 WAV；短片段补静音，过长片段优先重试更短译文，仍过长时在安全范围内调整语速。
6. 拼接中文音频；`video` 用 FFmpeg 删除原音轨并封装，`audio-only` 保存音频和字幕，`sidecar` 写入 mpv 播放清单/命令。

## 模型配置

CPU 默认：faster-whisper `small` + INT8，MeloTTS 中文 CPU。

CUDA 默认：faster-whisper `large-v3-turbo` + `int8_float16`，MeloTTS CUDA。TTS 后端通过配置抽象，后续可增加 Qwen3-TTS 0.6B，不改变流水线接口。

翻译默认配置：

```ini
TRANSLATION_BASE_URL=https://api.stepfun.com/step_plan/v1
TRANSLATION_MODEL=step-3.5-flash-2603
TRANSLATION_API_KEY=
```

密钥文件位于 `%USERPROFILE%\\.config\\youtube-chinese\\.env`，并加入 `.gitignore`。程序只读取环境变量或该文件，不在错误消息中打印 Authorization 头。

## 目录边界

```text
youtube_chinese/
  cli.py                 # 命令行入口
  config.py              # 配置、设备选择、秘密读取
  downloader.py          # yt-dlp 下载/仅音频/URL 解析
  transcriber.py         # 字幕解析与本地 Whisper
  translator.py          # StepFun 客户端、schema、重试、缓存
  tts/                   # TTS 后端适配器
  timeline.py            # 分段、时长调整、字幕
  media.py               # FFmpeg 输出与音轨检查
  sidecar.py             # mpv 外部音轨播放
```

## 错误处理与恢复

- 每个任务使用独立目录和 manifest；阶段完成后写入状态。
- 网络请求对 429/5xx 做有限指数退避；4xx 配置错误立即停止。
- 翻译和 TTS 结果落盘缓存，重启后复用。
- 缺少授权视频、API Key、FFmpeg、mpv 或模型文件时，给出单一可执行修复提示。
- 原始文件和中间文件由显式 `--keep-workdir` 控制，不默认删除用户数据。

## 测试与验收

- 单元测试：配置、字幕解析、分段、JSON schema、重试、缓存、字幕时间轴。
- 合成媒体测试：生成带原音轨的短 MP4，验证 `video` 输出只有中文音轨且 `audio-only` 不产生视频文件。
- CPU 端到端：使用一个用户有权处理的真实 URL，三个模式各成功一次。
- CUDA 验证：在 RTX 4060 机器执行文档中的安装和 smoke test，确认 CUDA 被识别、显存不溢出、核心模式可运行。
- 完成证据包括命令输出、产物路径、媒体流检查结果和测试报告；没有真实授权 URL 或不可访问 CUDA 时，不宣称对应验收已完成。

