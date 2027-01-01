"""Check this interpreter and open a disposable offline page. Never install anything."""
import argparse
import importlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import sys


def browsers(platform, env):
    """An explicit override is authoritative. Never look in a paper's working directory."""
    if env.get("CHROME_BIN"):
        path = Path(env["CHROME_BIN"])
        if not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError("CHROME_BIN must point to an executable browser (absolute path)")
        yield str(path)
        return
    if platform == "win32":
        for name in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe"):
            for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
                if env.get(key):
                    yield str(Path(env[key]) / name)
    else:
        if platform == "darwin":
            for name in ("Google Chrome", "Microsoft Edge", "Chromium"):
                for root in (Path("/Applications"), Path.home() / "Applications"):
                    yield str(root / (name + ".app") / "Contents/MacOS" / name)
        for name in ("google-chrome", "google-chrome-stable", "microsoft-edge", "microsoft-edge-stable",
                     "chromium", "chromium-browser"):
            path = shutil.which(name)
            if path and os.path.isabs(path):
                yield path
    yield None  # Playwright-managed headless Chromium, including an existing cached copy.


def launch(playwright):
    from playwright.sync_api import Error
    for path in browsers(sys.platform, os.environ):
        if path and not (os.path.isfile(path) and os.access(path, os.X_OK)):
            continue
        try:
            browser = playwright.chromium.launch(executable_path=path, headless=True,
                                                 args=["--disable-background-networking"])
            return browser, path or "playwright-chromium"
        except Error as exc:
            if os.environ.get("CHROME_BIN"):
                raise
            if path is None:
                if "Executable doesn't exist" in str(exc):
                    raise FileNotFoundError("No working Chrome, Edge or cached Chromium") from exc
                raise


def inspect(smoke=False):
    modules = {"pypdfium2": "pypdfium2", "Pillow": "PIL.Image", "playwright": "playwright.sync_api"}
    if smoke:
        modules["reportlab"] = "reportlab.pdfgen.canvas"
    missing, errors = [], []
    result = dict(python=sys.executable, version=sys.version.split()[0], platform=sys.platform,
                  missing=missing, errors=errors, browser=None)
    if sys.version_info < (3, 10) or sys.platform not in ("darwin", "linux", "win32"):
        errors.append("Use Python 3.10+ on macOS, Linux or Windows")
    minimum = {"pypdfium2": (4,), "Pillow": (10,), "playwright": (1, 49)}
    for name, module in modules.items():
        try:
            importlib.import_module(module)
            if name in minimum:
                found = version(name).split(".")[:len(minimum[name])]
                if tuple(map(int, found)) < minimum[name]:
                    raise ValueError("installed version is too old")
        except Exception as exc:
            missing.append(name)
            errors.append(f"{name}: {exc}")
    if not errors:
        from playwright.sync_api import sync_playwright
        try:
            with sync_playwright() as pw:
                browser, name = launch(pw)
                try:
                    browser.new_page(offline=True).close()
                finally:
                    browser.close()
                result["browser"] = name
        except Exception as exc:
            result["needs_browser"] = isinstance(exc, FileNotFoundError) and not os.getenv("CHROME_BIN")
            errors.append(str(exc)[:900])
    result["ok"] = not errors
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Also check the test-only PDF generator")
    report = inspect(parser.parse_args().smoke)
    print(json.dumps(report))
    sys.exit(0 if report["ok"] else 1)
