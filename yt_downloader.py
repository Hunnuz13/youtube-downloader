"""
YouTube Downloader - a modern desktop app for macOS and Windows.

1. Paste a YouTube video or playlist link and click "Fetch"
2. For a playlist, tick the videos you want
3. Pick a quality (e.g. 1080p, 720p, Audio only MP3) and a folder
4. Click "Download" - the app shows the time left for the whole job

Run:       python yt_downloader.py
Requires:  pip install -r requirements.txt   (yt-dlp, imageio-ffmpeg, customtkinter)

This file only checks the requirements and starts the app; the code lives in
the `downloader` package (see downloader/__init__.py for how it is organised).
"""

import importlib.util
import sys

REQUIRED = {"customtkinter": "customtkinter", "yt_dlp": "yt-dlp"}  # module -> pip name


def main() -> None:
    if "--self-test" in sys.argv:  # used to check packaged builds; see downloader/selftest.py
        from downloader.selftest import run

        sys.exit(run(sys.argv[sys.argv.index("--self-test") + 1:]))

    missing = [pip for module, pip in REQUIRED.items() if importlib.util.find_spec(module) is None]
    if missing:
        import tkinter as tk
        from tkinter import messagebox

        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Missing packages",
            f"Not installed: {', '.join(missing)}\n\nRun:  pip install -r requirements.txt",
        )
        return

    from downloader.ui.app import main as run_app

    run_app()


if __name__ == "__main__":
    main()
