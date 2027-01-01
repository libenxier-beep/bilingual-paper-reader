# 自动安装与排障

由主控从技能目录执行。仅配置受信任的技能副本。不要在论文目录运行来源不明的安装脚本，也不要上传 PDF 来检测依赖。

1. 优先使用已有的 `.venv/Scripts/python.exe`（Windows）或 `.venv/bin/python`（macOS、Linux）。否则查宿主 Python、`python`、`python3`、`py -3`，最低版本 3.10。Python 版本不足时换解释器，不改系统默认版本。
2. 没有可用 Python 时，优先用已有 uv。如果二者都没有且允许安装，按 [uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/) 取对应平台的独立安装器，用 [UV_UNMANAGED_INSTALL](https://docs.astral.sh/uv/reference/installer/) 指定用户可写的专属目录，例如用户主目录的 `.local/share/bilingual-paper-reader/bin`。只在当前进程中把该目录加入 PATH。无需修改 Shell 配置、提升权限或关闭安全检查。用 `uv run --no-project --python 3.12 python -B scripts/setup.py` 准备环境。
3. 有合适的 Python 时直接执行 `python -B scripts/setup.py`。先探测已有环境，缺包时优先使用 uv，或使用 venv 和 pip，仅改动本技能的 `.venv`。可设 `USE_UV=0` 强制 pip。仅开发测试使用 `--test` 额外安装 reportlab。返回 JSON 中的 python 是后续命令用的绝对路径，无需激活虚拟环境。
4. 浏览器自动探测遵循显式 `CHROME_BIN`、本机 Chrome 或 Edge 等、Playwright 缓存的顺序。指定路径无效先修正或取消变量。没有可用浏览器时按需下载无界面 Chromium 及配套组件。安装脚本不会安装系统共享库。Linux 若缺库，按错误说明列明缺项，未获授权不使用 sudo。
5. 禁止联网、未获写入权限或依赖无法补齐时，保留进度，说明失败步骤。已有同名目录或坏掉的虚拟环境时不要强制覆盖或删除。仅检查可用性可运行 `python -B scripts/doctor.py`。它会在临时浏览器里创建离线空白页，随后关闭浏览器，不会执行安装。通过后继续原任务。
