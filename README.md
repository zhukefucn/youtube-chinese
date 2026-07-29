# YouTube Chinese

个人使用的 YouTube 中文配音工具。当前开发顺序是先完成 CPU 流程，再在 RTX 4060 上验证 CUDA。

配置文件：`%USERPROFILE%\\.config\\youtube-chinese\\.env`。不要把 API Key 写入仓库。

```powershell
& .\.venv\Scripts\python.exe -m pip install -e ".[test]"
& .\.venv\Scripts\python.exe -m pytest
```
