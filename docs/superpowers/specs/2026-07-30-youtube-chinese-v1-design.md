# YouTube Chinese v1.0 产品化输出设计

## 目标

将当前个人使用的中文配音流水线整理为“输入视频 URL，输出中文配音 MP4”的正式 1.0 版本。原视频画面必须保留，原始音频必须被中文配音替换；每次任务都要可追溯且不能覆盖历史任务。

## 用户体验

完成一次配置后，用户在项目目录执行：

```powershell
youtube-chinese "视频URL"
```

命令默认使用 `video` 模式和 `.env` 中的 CPU/CUDA 配置，返回原始视频、中文配音 MP4、中文 WAV、字幕和任务目录路径。原有 `audio-only` 与 `sidecar` 模式继续保留，通过 `--mode` 显式选择。

## 输出与任务隔离

每次任务生成独立目录：

```text
work/<timestamp>-<url-hash>/
├─ original.mp4
├─ chinese-dubbed.mp4
├─ chinese.wav
├─ chinese.srt
├─ manifest.json
├─ transcript.json
└─ translated.json
```

最终中文 MP4 同步复制到统一目录：

```text
output/chinese-dubbed-<timestamp>-<url-hash>.mp4
```

任务目录和输出目录均默认加入 Git 忽略规则；程序不删除历史任务。`--resume` 只针对指定任务目录恢复，不改变其他任务。

## 实现边界

- 下载、视频画面和媒体封装继续使用现有 yt-dlp/FFmpeg 组件。
- 中文转录、翻译、TTS 和音频合成流程保持不变。
- `video` 模式映射原视频的视频流和中文音频流，不保留原始音频流。
- `audio-only`、`sidecar` 使用独立任务目录，且不产生 MP4。
- 不在本次 1.0 中增加 GUI、账号体系、批量队列或新的翻译/TTS 后端。

## 验收标准

1. 只传入 URL 时默认生成中文配音 MP4。
2. 原始视频与中文配音 MP4 同时存在。
3. 输出 MP4 恰好包含一个视频流和一个音频流，且音频不是原始音频。
4. 连续处理两个 URL 不会互相覆盖。
5. 相同 URL 重复处理也会产生独立任务记录。
6. 既有 CPU/CUDA、audio-only、sidecar、MCP 和 Skill 测试保持通过。
7. 使用说明覆盖安装、配置、日常命令、目录、恢复和故障排查。
