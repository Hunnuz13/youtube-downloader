"""Checks that a packaged app has everything it needs.

    "YouTube Downloader" --self-test [VIDEO_URL] [OUTPUT_FILE]

Exit code 0 means every check passed. Results are printed and, because a
windowed Windows app has no console, also written to OUTPUT_FILE if given.
With a VIDEO_URL it also downloads that video as a 144p-360p MP4 and an MP3
into a temporary folder (needs internet).
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path


def run(args: list[str]) -> int:
    url = args[0] if args and args[0].startswith("http") else None
    report = Path(args[-1]) if args and not args[-1].startswith("http") else None
    lines: list[str] = []
    failed = False

    def check(name: str, fn) -> None:
        nonlocal failed
        try:
            lines.append(f"PASS  {name}: {fn()}")
        except Exception as e:  # report every failure, don't stop at the first
            failed = True
            lines.append(f"FAIL  {name}: {e!r}")

    def ui_imports():
        import customtkinter

        from .ui import app  # proves the window code was bundled

        assert app.DownloaderApp
        theme = Path(customtkinter.__file__).parent / "assets" / "themes" / "blue.json"
        assert theme.is_file(), f"missing {theme}"
        return f"customtkinter {customtkinter.__version__}"

    def ffmpeg():
        from .ytdlp_client import find_ffmpeg

        exe = find_ffmpeg()
        assert exe, "bundled ffmpeg not found"
        out = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=30)
        assert out.returncode == 0, out.stderr[-200:]
        return out.stdout.splitlines()[0][:60]

    def youtube_extractor():
        import yt_dlp
        from yt_dlp.extractor import gen_extractor_classes

        names = {ie.IE_NAME for ie in gen_extractor_classes()}
        assert {"youtube", "youtube:tab"} <= names, "YouTube extractors missing"
        return f"yt-dlp {yt_dlp.version.__version__}"

    check("window toolkit", ui_imports)
    check("ffmpeg", ffmpeg)
    check("yt-dlp", youtube_extractor)

    if url:
        def download(quality):
            from .download import DownloadJob
            from .ytdlp_client import YouTubeClient

            client = YouTubeClient()
            source = client.fetch(url)
            with tempfile.TemporaryDirectory() as folder:
                result = DownloadJob(client, source.items, quality, folder).run()
                files = [p.name for p in Path(folder).iterdir()]
            assert result.saved == 1, result.failures or "nothing saved"
            return ", ".join(files)

        from .quality import AUDIO_ONLY, VideoQuality

        check("download MP4", lambda: download(VideoQuality(360)))
        check("download MP3", lambda: download(AUDIO_ONLY))

    lines.append("RESULT: " + ("FAILED" if failed else "OK"))
    text = "\n".join(lines)
    print(text)
    if report:
        report.write_text(text + "\n", encoding="utf-8")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
