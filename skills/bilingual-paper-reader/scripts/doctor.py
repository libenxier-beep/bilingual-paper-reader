"""检查本地精读环境。只查依赖，不启动浏览器或执行集成测试。"""
import sys
sys.dont_write_bytecode = True

import argparse
import importlib
import json
import os
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scripts", type=Path, default=Path(__file__).parent,
                        help="从指定的 scripts 目录解析 playwright")
    parser.add_argument("--smoke", action="store_true", help="另查集成测试依赖 reportlab")
    args = parser.parse_args()
    scripts = args.scripts.resolve()
    errors = []
    if sys.version_info < (3, 10):
        errors.append("请将 PY 指向 Python 3.10 或更高版本")
    if sys.platform not in ("darwin", "linux"):
        errors.append("请在 macOS 或 Linux 上运行")

    modules = {"fcntl": "fcntl", "pypdfium2": "pypdfium2", "Pillow": "PIL.Image"}
    if args.smoke:
        modules["reportlab"] = "reportlab.pdfgen.canvas"
    for name, module in modules.items():
        try:
            importlib.import_module(module)
        except Exception as exc:
            errors.append(f"{name} 导入失败，请检查 PY 环境（{str(exc)[:120]}）")

    node = shutil.which("node")
    node_version = playwright = None
    if not scripts.is_dir():
        errors.append("--scripts 需要指向已有脚本目录")
    if not node:
        errors.append("PATH 中找不到 Node.js，请检查 node 所在目录")
    elif scripts.is_dir():
        try:
            # Node eval starts module lookup in cwd, matching the browser script.
            probe = subprocess.run(
                [node, "-e", "console.log(process.version);console.log(require.resolve('playwright'))"], cwd=scripts,
                capture_output=True, text=True, timeout=10,
            )
            lines = probe.stdout.splitlines()
            node_version = lines[0] if lines else None
            if probe.returncode or len(lines) < 2:
                errors.append("脚本目录无法解析 playwright，请检查 node_modules 或 NODE_PATH")
            else:
                playwright = lines[-1]
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"Node.js 检查失败（{exc}）")

    chrome = os.environ.get("CHROME_BIN") or "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
    if not os.path.isabs(chrome) or not os.path.isfile(chrome) or not os.access(chrome, os.X_OK):
        errors.append("请将 CHROME_BIN 指向本机可执行 Chrome 的绝对路径")

    print(json.dumps(dict(ok=not errors, python=sys.executable, version=sys.version.split()[0],
                          platform=sys.platform, checked_modules=list(modules),
                          node=node, node_version=node_version,
                          scripts=str(scripts), playwright=playwright, chrome=chrome,
                          errors=errors), ensure_ascii=False))
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
