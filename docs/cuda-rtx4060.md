# RTX 4060 CUDA 验证说明

## 安装

```powershell
git clone https://github.com/zhukefucn/youtube-chinese.git
cd youtube-chinese
python -m venv .venv-cuda
& .\.venv-cuda\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test,cuda,mcp]"
python -m pip install torch==2.11.0 torchvision==0.26.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
```

确认 GPU：

```powershell
nvidia-smi
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
youtube-chinese doctor --profile cuda
```

## 默认用法：URL 直接输出中文 MP4

在 `%USERPROFILE%\.config\youtube-chinese\.env` 中设置：

```ini
YOUTUBE_CHINESE_PROFILE=cuda
```

然后执行：

```powershell
youtube-chinese "已获授权的视频URL"
```

默认模式是 `video`：保留原视频画面，移除原音轨，生成中文配音 MP4。原视频保存在 `work\<task>\original.mp4`，最终文件保存在 `output\`。

## CUDA 三模式验收

```powershell
$URL = "已获授权的视频URL"

# 只生成中文 WAV/SRT，不保存视频
youtube-chinese "$URL" --mode audio-only --profile cuda

# 生成中文配音 MP4
youtube-chinese "$URL" --mode video --profile cuda

# 在线播放原视频，使用中文外部音轨
youtube-chinese "$URL" --mode sidecar --profile cuda
```

验收时记录耗时、峰值显存和输出路径，并用 FFprobe 检查 `video` 输出只有一个视频流和一个中文音频流，且没有原始音频流。

## 常见问题

- `cuda.available=false`：先检查 `nvidia-smi`、PyTorch CUDA wheel 和驱动版本。
- CUDA 显存不足：先使用较短视频，或通过配置指定较小的 Whisper 模型。
- URL 无法下载：先运行 `yt-dlp --simulate --no-playlist "视频URL"`。
- 真实视频只应处理你拥有或明确获授权的视频。
