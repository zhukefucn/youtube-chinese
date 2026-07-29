# YouTube Chinese

个人使用的 YouTube 中文配音工具。当前开发顺序是先完成 CPU 流程，再在 RTX 4060 上验证 CUDA。

配置文件：`%USERPROFILE%\\.config\\youtube-chinese\\.env`。不要把 API Key 写入仓库。

```powershell
& .\.venv\Scripts\python.exe -m pip install -e ".[test]"
& .\.venv\Scripts\python.exe -m pytest
```

CPU/CUDA extras install the downloader, local Whisper adapter, Piper local TTS and StepFun client. The default backend is Piper; place the downloaded `zh_CN-huayan-medium.onnx` and its `.json` beside it under `%USERPROFILE%\\.config\\youtube-chinese\\models`, or set `PIPER_MODEL_PATH`. MeloTTS remains an optional backend (`TTS_BACKEND=melotts`) for a Python/PyTorch environment where its upstream installation is supported.

## 三种模式

```powershell
youtube-chinese "$URL" --mode video --profile cpu
youtube-chinese "$URL" --mode audio-only --profile cpu
youtube-chinese "$URL" --mode sidecar --profile cpu
```

`video` 输出删除原音轨的中文 MP4；`audio-only` 只输出中文 WAV 和 SRT，不保存视频；`sidecar` 需要 mpv，并在可见窗口播放远程视频、使用本地中文音频。

StepFun 配置示例：

```ini
TRANSLATION_BASE_URL=https://api.stepfun.com/step_plan/v1
TRANSLATION_MODEL=step-3.5-flash-2603
TRANSLATION_API_KEY=请填入本机密钥
```

先运行 `youtube-chinese doctor` 检查脱敏配置。真实视频只应处理你拥有或明确获授权的视频。
