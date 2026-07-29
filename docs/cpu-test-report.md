# CPU 验证报告

## 已完成

- 工作分支：`feat/cpu-implementation`
- 验证命令：`.venv\\Scripts\\python.exe -m pytest -q`
- 最近一次结果：18 passed
- 覆盖：配置脱敏、VTT 解析、StepFun 响应校验与 429 重试、缓存/manifest、时间轴、FFmpeg 去原音轨、sidecar 参数、audio-only 不生成视频、CLI 三模式分发。

## 本地合成媒体

```powershell
& .\.venv\Scripts\python.exe scripts\synthetic_fixture.py work\fixture
& .\.venv\Scripts\python.exe -m pytest -q
```

该 fixture 只用于测试媒体封装，不代表真实 URL 端到端验收。

## 未完成的外部验收

真实 YouTube URL 需要用户确认拥有处理权限，并且需要在本机配置 StepFun API Key 和本地 TTS/Whisper 模型。当前报告不宣称真实 URL 已通过；拿到授权 URL 后应分别执行：

当前 CPU venv 已安装 `faster-whisper`、`yt-dlp` 和 `openai`。PyPI 上的 MeloTTS 0.1.1 在 Python 3.13 构建阶段失败，原因是上游源码包缺少 `requirements.txt`；因此 MeloTTS 模型尚未安装，需在 Python 3.11/3.12 环境或可访问上游源码的环境中按其官方安装说明处理。

```powershell
youtube-chinese "$URL" --mode video --profile cpu
youtube-chinese "$URL" --mode audio-only --profile cpu
youtube-chinese "$URL" --mode sidecar --profile cpu
```

完成后把输出路径、耗时、媒体流检查和错误重试结果追加到本报告。
