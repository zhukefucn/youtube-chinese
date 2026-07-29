# CPU 验证报告

## 已完成

- 工作分支：`feat/cpu-implementation`
- 验证命令：`.venv\\Scripts\\python.exe -m pytest -q`
- 最近一次结果：21 passed
- 覆盖：配置脱敏、VTT 解析、StepFun 响应校验与 429 重试、缓存/manifest、时间轴、FFmpeg 去原音轨、sidecar 参数、audio-only 不生成视频、CLI 三模式分发。

## 本地合成媒体

```powershell
& .\.venv\Scripts\python.exe scripts\synthetic_fixture.py work\fixture
& .\.venv\Scripts\python.exe -m pytest -q
```

该 fixture 只用于测试媒体封装，不代表真实 URL 端到端验收。

## 未完成的外部验收

真实 YouTube URL 需要用户确认拥有处理权限，并且需要在本机配置 StepFun API Key 和本地 TTS/Whisper 模型。当前报告不宣称真实 URL 已通过；拿到授权 URL 后应分别执行：

当前 CPU venv 已安装 `faster-whisper`、`yt-dlp`、`openai` 和 `piper-tts`。默认 CPU TTS 为 Piper；模型放在 `%USERPROFILE%\\.config\\youtube-chinese\\models\\zh_CN-huayan-medium.onnx`，也可用 `PIPER_MODEL_PATH` 指定。Windows/Python 3.13 实测 `onnxruntime==1.20.1` 可正常启动 Piper，因此 extras 将其限制在 `>=1.20,<1.21`；较新的 1.22/1.28 在本机 DLL 初始化失败。faster-whisper 实测需将 `ctranslate2` 限制在 `>=4.6,<4.7`，并使用 `setuptools<81`，否则模型加载会发生原生访问冲突或缺少 `pkg_resources`。本地 Whisper 模型已成功加载并完成合成媒体转录调用。Piper 本地合成 smoke test 已成功生成 WAV。PyPI 上的 MeloTTS 0.1.1 在 Python 3.13 构建阶段失败，原因是上游源码包缺少 `requirements.txt`；切换到 MeloTTS 时需使用 Python 3.11/3.12 或可访问上游源码的环境。

```powershell
youtube-chinese "$URL" --mode video --profile cpu
youtube-chinese "$URL" --mode audio-only --profile cpu
youtube-chinese "$URL" --mode sidecar --profile cpu
```

拿到授权 URL 后，推荐用验收脚本一次执行并检查三种模式：

```powershell
& .\.venv\Scripts\python.exe scripts\real_e2e.py "$URL" --confirm-authorized --profile cpu --mode all --work-root work\real-e2e
```

脚本只输出产物路径、媒体流和模式结果，不输出 API Key；`sidecar` 默认只生成 mpv 命令，增加 `--launch-sidecar` 才会启动可见播放器。

完成后把输出路径、耗时、媒体流检查和错误重试结果追加到本报告。

## 本地合成媒体三模式证据

在不访问外部视频的情况下，使用 `scripts/synthetic_fixture.py` 生成的 3 秒 MP4，并使用真实 Piper 中文模型完成了三种模式的本地合成验证：

- `audio-only`：生成 `work/e2e-audio-only/chinese.wav` 和 `chinese.srt`，未生成 MP4。
- `video`：生成 `work/e2e-video/chinese-dubbed.mp4`；FFmpeg 流检查为 `video=1, audio=1`，`verify_no_original_audio` 返回 `True`。
- `sidecar`：生成 `work/e2e-sidecar/chinese.wav` 和字幕，并生成可交给 mpv 的 `--audio-file` 命令；当前机器未安装 mpv，因此未启动可见播放器。

该证据验证了本地 TTS、时间轴拼接、字幕输出、视频去原音轨和三种模式分发；它不替代授权 YouTube URL 的端到端验收。

依赖复核：清理实验性 MeloTTS 包并补齐 onnxruntime 运行依赖后，`pip check` 返回 `No broken requirements found.`。

## 授权 YouTube URL CPU 验收证据

授权 URL：`https://www.youtube.com/watch?v=Iu7Pdt_bQoM`。为控制 CPU 时长，本次验收使用 `--whisper-model tiny`；默认 CPU profile 仍为 `small`。

- `audio-only` 已完整成功：`work/real-e2e-run2/audio-only/chinese.wav`、`chinese.srt`。
- `video` 已成功生成：`work/real-e2e-run2/video/chinese-dubbed.mp4`。下载器先合并 yt-dlp 产生的独立视频 MP4/音频 WebM，再叠加中文音轨；最终检查为 `{'video': 1, 'audio': 1}`，`verify_no_original_audio=True`。
- `sidecar` 已生成同一授权 URL 的 mpv 命令：`mpv --force-window=immediate --audio-file=work\\real-e2e-run2\\audio-only\\chinese.wav -- <URL>`；音频文件存在且该目录无 MP4。随后安装官方 Windows mpv 便携版 `v0.41.0`，使用该 URL 和本地音频执行了 `--length=5` 播放 smoke test，进程返回 0。
