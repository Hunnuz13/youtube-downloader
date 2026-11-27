"""
Build a ready-to-run app with PyInstaller.

    pip install -r requirements.txt pyinstaller
    python build.py

Run it on the system you are building for (PyInstaller can't cross-compile):

  macOS    ->  release/YouTube-Downloader-macOS.zip   (contains "YouTube Downloader.app")
  Windows  ->  release/YouTube-Downloader-Windows.exe (single file)

GitHub Actions runs this on both systems for every release (see
.github/workflows/release.yml).
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import PyInstaller.__main__

APP_NAME = "YouTube Downloader"
ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
RELEASE = ROOT / "release"


def pyinstaller(*extra: str) -> None:
    PyInstaller.__main__.run([
        str(ROOT / "yt_downloader.py"),
        "--name", APP_NAME,
        "--windowed",  # no console window
        "--noconfirm",
        "--clean",
        # CustomTkinter's themes and the bundled ffmpeg program are data files,
        # which PyInstaller doesn't find by following imports.
        "--collect-data", "customtkinter",
        "--collect-all", "imageio_ffmpeg",
        "--distpath", str(DIST),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        *extra,
    ])


def build_macos() -> Path:
    pyinstaller("--osx-bundle-identifier", "io.github.hunnuz13.youtube-downloader")
    app = DIST / f"{APP_NAME}.app"
    out = RELEASE / "YouTube-Downloader-macOS.zip"
    # ditto keeps the app bundle's symlinks, permissions and signature intact.
    subprocess.run(["ditto", "-c", "-k", "--keepParent", str(app), str(out)], check=True)
    return out


def build_windows() -> Path:
    pyinstaller("--onefile")
    out = RELEASE / "YouTube-Downloader-Windows.exe"
    shutil.copy2(DIST / f"{APP_NAME}.exe", out)
    return out


def main() -> None:
    os.chdir(ROOT)
    shutil.rmtree(RELEASE, ignore_errors=True)
    RELEASE.mkdir()
    if sys.platform == "darwin":
        out = build_macos()
    elif sys.platform.startswith("win"):
        out = build_windows()
    else:
        sys.exit("Builds are made on macOS or Windows. On Linux, run from source (see README).")
    print(f"\nBuilt: {out}  ({out.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
