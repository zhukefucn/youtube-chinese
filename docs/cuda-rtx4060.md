# RTX 4060 CUDA 验证

目标机器：NVIDIA GeForce RTX 4060 Laptop GPU，约 8GB 显存。请在目标机器新建独立虚拟环境，不要把本机 CPU `.venv` 复制过去。

## 安装

```powershell
git clone https://github.com/zhukefucn/youtube-chinese.git
cd youtube-chinese
python -m venv .venv
& .\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

先按 PyTorch 官方安装选择器为 Windows/Pip/CUDA 选择匹配 wheel；当前可用的 CUDA 12.8 示例是：

```powershell
python -m pip install torch==2.11.0 torchvision==0.26.0 torchaudio==2.11.0 --index-url https://download.pytorch.org/whl/cu128
```

来源：[PyTorch Previous Versions](https://pytorch.org/get-started/previous-versions/)。若目标机驱动或官方选择器要求其他 CUDA wheel，以选择器结果为准。

安装本项目可选依赖、FFmpeg、mpv，并下载 faster-whisper 与 MeloTTS 模型。模型缓存放在用户缓存目录，不进入 Git 仓库。

## Smoke test

```powershell
nvidia-smi
youtube-chinese doctor
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0) if torch.cuda.is_available() else '')"
python -m pytest -q
```

预期：`doctor` 显示 `cuda.available=true` 和 RTX 4060，测试全绿。之后使用一条用户有权处理的短 URL：

```powershell
$env:YOUTUBE_CHINESE_PROFILE="cuda"
youtube-chinese "$URL" --mode audio-only --profile cuda
youtube-chinese "$URL" --mode video --profile cuda
youtube-chinese "$URL" --mode sidecar --profile cuda
```

记录每次运行的耗时、峰值显存、输出路径，并检查 `video` 输出只有一个视频流和一个中文音频流。当前仓库无法代替目标 CUDA 机器完成这一步。
