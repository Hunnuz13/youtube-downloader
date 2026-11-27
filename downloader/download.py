"""Downloading a list of videos, with progress, retries and cancelling."""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass, field

from yt_dlp.utils import DownloadCancelled, sanitize_filename

from .eta import EtaTracker
from .models import MediaItem
from .quality import Quality
from .ytdlp_client import YouTubeClient, clean_error, is_network_error


@dataclass
class DownloadResult:
    saved: int
    count: int
    outdir: str
    elapsed: float
    rate: float | None  # bytes per second over the whole job
    cancelled: bool = False
    failures: list[tuple[str, str]] = field(default_factory=list)  # (title, reason)


class DownloadListener:
    """Follows a DownloadJob. Called on the download thread; override what you need."""

    def item_started(self, index: int, count: int, item: MediaItem) -> None: ...

    def status(self, text: str) -> None: ...

    def finished(self, result: DownloadResult) -> None: ...


class _ItemProgress:
    """yt-dlp hooks for one video.

    A video often arrives as two parts (video stream, then audio stream). Knowing
    every part up front lets progress and time left cover the whole file.
    """

    def __init__(self, tracker: EtaTracker, listener: DownloadListener,
                 cancel: threading.Event):
        self._tracker = tracker
        self._listener = listener
        self._cancel = cancel
        self._part_ids: list[str] = []
        self._part_sizes: list[int] = []
        self._files: set[str] = set()

    def expect(self, info: dict) -> None:
        parts = info.get("requested_formats") or [info]
        self._part_ids = [p.get("format_id") for p in parts]
        self._part_sizes = [p.get("filesize") or p.get("filesize_approx") or 0 for p in parts]

    def on_progress(self, d: dict) -> None:
        if self._cancel.is_set():
            raise DownloadCancelled("cancelled")
        for key in ("tmpfilename", "filename"):
            if d.get(key):
                self._files.add(d[key])
        fid = (d.get("info_dict") or {}).get("format_id")
        idx = self._part_ids.index(fid) if fid in self._part_ids else 0
        size = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
        if self._part_sizes and size:
            self._part_sizes[idx] = size  # the live size beats the advance estimate
        before = sum(self._part_sizes[:idx])
        total = sum(self._part_sizes) if self._part_sizes else size
        if d["status"] == "downloading":
            self._tracker.update(before + (d.get("downloaded_bytes") or 0), total,
                                 d.get("speed"))
        elif d["status"] == "finished":
            self._tracker.update(before + size, total, None)
            if idx >= len(self._part_ids) - 1:
                self._tracker.downloads_finished()
                self._listener.status("Finishing up…")

    def on_postprocess(self, d: dict) -> None:
        if d.get("status") != "started":
            return
        name = d.get("postprocessor", "")
        if name == "Merger":
            self._listener.status("Merging video and audio…")
        elif name == "ExtractAudio":
            self._listener.status("Converting to MP3…")

    def remove_partial_files(self) -> None:
        for path in self._files:
            for p in (path, path + ".ytdl"):
                try:
                    os.remove(p)
                except OSError:
                    pass


class DownloadJob:
    """Downloads `items` one after another at one quality.

    Create it, read `tracker` for live progress, call `start()` to run it on a
    background thread, and `cancel()` to stop it. The listener hears about each
    video and gets a DownloadResult at the end.
    """

    ATTEMPTS = 3  # tries per video; a retry resumes the partly downloaded file

    def __init__(self, client: YouTubeClient, items: list[MediaItem], quality: Quality,
                 folder: str, subfolder: str | None = None,
                 listener: DownloadListener | None = None):
        self.client = client
        self.items = items
        self.quality = quality
        self.folder = folder
        self.subfolder = subfolder
        self.listener = listener or DownloadListener()
        self.tracker = EtaTracker([it.duration for it in items])
        self._cancel = threading.Event()
        # Playlist files are numbered by playlist position: '07 - Title [id].mp4'
        self._number_width = max(2, len(str(max(it.index for it in items))))

    @property
    def cancelled(self) -> bool:
        return self._cancel.is_set()

    def cancel(self) -> None:
        self._cancel.set()

    def start(self) -> threading.Thread:
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        return thread

    def run(self) -> DownloadResult:
        """Download everything (blocking). Returns and reports the result."""
        outdir = self._output_dir()
        result = DownloadResult(saved=0, count=len(self.items), outdir=outdir,
                                elapsed=0.0, rate=None)
        for i, item in enumerate(self.items):
            if self.cancelled:
                result.cancelled = True
                break
            self.tracker.start_item(i)
            self.listener.item_started(i, len(self.items), item)
            progress = _ItemProgress(self.tracker, self.listener, self._cancel)
            try:
                self._download_with_retries(item, progress, outdir)
            except DownloadCancelled:
                progress.remove_partial_files()
                result.cancelled = True
                break
            except Exception as e:
                result.failures.append((item.title, clean_error(e)))
                self.tracker.finish_item(ok=False)
            else:
                result.saved += 1
                self.tracker.finish_item(ok=True)

        result.elapsed = time.monotonic() - self.tracker.started
        result.rate = self.tracker.average_rate()
        self.listener.finished(result)
        return result

    def _output_dir(self) -> str:
        if not self.subfolder:
            return self.folder
        outdir = os.path.join(self.folder, sanitize_filename(self.subfolder) or "Playlist")
        os.makedirs(outdir, exist_ok=True)
        return outdir

    def _download_with_retries(self, item: MediaItem, progress: _ItemProgress,
                               outdir: str) -> None:
        for attempt in range(1, self.ATTEMPTS + 1):
            try:
                self._download_once(item, progress, outdir, attempt)
                return
            except DownloadCancelled:
                raise
            except Exception as e:
                if self.cancelled:
                    raise DownloadCancelled("cancelled") from e
                if attempt == self.ATTEMPTS or not is_network_error(e):
                    raise  # private, removed, etc.: retrying won't help

    def _download_once(self, item: MediaItem, progress: _ItemProgress, outdir: str,
                       attempt: int) -> None:
        prefix = f"{item.index:0{self._number_width}d} - " if self.subfolder else ""
        options = {
            "outtmpl": os.path.join(outdir.replace("%", "%%"),
                                    prefix + "%(title)s [%(id)s].%(ext)s"),
            "noplaylist": True,
            "noprogress": True,
            "progress_hooks": [progress.on_progress],
            "postprocessor_hooks": [progress.on_postprocess],
            **self.quality.ydl_options(),
        }
        with self.client.open(**options) as ydl:
            self.listener.status("Preparing…" if attempt == 1 else
                                 f"Connection problem, retrying ({attempt}/{self.ATTEMPTS})…")
            info = ydl.extract_info(item.url, download=False)
            progress.expect(info)
            self.listener.status("Downloading…")
            ydl.process_ie_result(info, download=True)  # resumes a .part file
