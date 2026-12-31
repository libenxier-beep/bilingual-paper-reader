"""Reuse a ready environment, otherwise install in the skill's own .venv."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
ENV = ROOT / ".venv"
PYTHON = ENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
DOCTOR = ROOT / "scripts" / "doctor.py"


def run(*cmd):
    subprocess.run(cmd, cwd=ROOT, check=True, stdout=sys.stderr)


def probe(python, test):
    cmd = [python, "-B", DOCTOR] + (["--smoke"] if test else [])
    result = subprocess.run(cmd, cwd=ROOT, capture_output=True, encoding="utf8", errors="replace")
    if not result.stdout.strip():
        raise RuntimeError(result.stderr.strip() or "Cannot start " + str(python))
    return json.loads(result.stdout)


def prepare(test=False):
    if sys.platform not in ("darwin", "linux", "win32"):
        raise RuntimeError("Use Windows, macOS or Linux")
    if sys.version_info < (3, 10):
        raise RuntimeError("Use Python 3.10+ or uv run --no-project --python 3.12 scripts/setup.py")
    # Never run a package manager on the normal, already-configured path.
    python = PYTHON if PYTHON.is_file() else Path(sys.executable)
    report = probe(python, test)
    if report["missing"] and python == PYTHON and Path(sys.executable) != PYTHON:
        host = probe(sys.executable, test)
        if not host["missing"]:
            report, python = host, Path(sys.executable)
    if report["missing"]:
        uv = shutil.which("uv") if os.getenv("USE_UV") != "0" else None
        if not PYTHON.is_file():
            if ENV.exists():
                raise RuntimeError(f"Incomplete environment at {ENV}. Move it aside before retrying.")
            if uv:
                run(uv, "venv", "--python", sys.executable, ENV)
            else:
                run(sys.executable, "-m", "venv", ENV)
        python = PYTHON
        if uv:
            install = [uv, "pip", "install", "--python", python]
        else:
            if subprocess.call([python, "-m", "pip", "--version"], stdout=subprocess.DEVNULL,
                               stderr=subprocess.DEVNULL):
                run(python, "-m", "ensurepip")
            install = [python, "-m", "pip", "install", "--disable-pip-version-check"]
        run(*install, "-r", ROOT / "requirements.txt", *(["reportlab"] if test else []))
        report = probe(python, test)
    if report.get("needs_browser"):
        # Do not replace a user's browser or request system packages.
        os.environ["PLAYWRIGHT_SKIP_BROWSER_GC"] = "1"
        run(python, "-m", "playwright", "install", "--only-shell", "chromium")
        report = probe(python, test)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--test", action="store_true", help="Include the synthetic PDF tests")
    args = parser.parse_args()
    try:
        report = prepare(args.test)
    except (OSError, RuntimeError, ValueError, subprocess.CalledProcessError) as exc:
        report = dict(ok=False, errors=[str(exc)])
    print(json.dumps(report))
    sys.exit(0 if report["ok"] else 1)
