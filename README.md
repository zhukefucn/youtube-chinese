# YouTube Chinese 1.0

个人使用的视频中文配音工具：输入一个明确获授权的视频 URL，保留原画面，将原音轨替换为中文配音，输出新的 MP4。

## 最简用法

完成一次安装和配置后，在项目目录执行：

```powershell
youtube-chinese "视频URL"
```

默认就是 `video` 模式。原始视频和任务中间文件保存在 `work\`，最终中文 MP4 保存在 `output\`。

完整说明见：[docs/v1.0-使用说明.md](docs/v1.0-使用说明.md)。

## 三种模式

```powershell
# 默认：输出中文配音 MP4
youtube-chinese "视频URL"

# 只生成中文 WAV 和 SRT，不保存视频
youtube-chinese "视频URL" --mode audio-only

# 在线播放原视频，使用本地中文音频作为外部音轨
youtube-chinese "视频URL" --mode sidecar
```

真实视频只应处理你拥有或明确获授权的视频。翻译 API Key 只放在本机配置文件中，不要写入仓库。
