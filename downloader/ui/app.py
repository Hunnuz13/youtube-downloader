"""The main window: wires the panels to YouTubeClient and DownloadJob."""

from __future__ import annotations

import os
import subprocess
import sys
import threading
from pathlib import Path
from tkinter import messagebox

import customtkinter as ctk

from ..download import DownloadJob
from ..formatting import fmt_bytes, fmt_duration, shorten
from ..models import MediaSource
from ..ytdlp_client import LinkKind, YouTubeClient, clean_error
from .components import Header, LinkBar, MediaPanel, OptionsPanel, ProgressPanel
from .events import (BusListener, DownloadFinished, EventBus, FetchFailed, FetchSucceeded,
                     ItemStarted, StatusChanged)
from .theme import ERROR, SUCCESS


def default_download_dir() -> str:
    downloads = Path.home() / "Downloads"
    return str(downloads if downloads.is_dir() else Path.home())


def open_folder(path: str) -> None:
    if sys.platform.startswith("win"):
        os.startfile(path)  # type: ignore[attr-defined]
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    else:
        subprocess.Popen(["xdg-open", path])


class DownloaderApp:
    """Controller: holds the app's state, reacts to panel callbacks and worker events."""

    def __init__(self, root: ctk.CTk, client: YouTubeClient | None = None):
        self.root = root
        self.client = client or YouTubeClient()
        self.source: MediaSource | None = None
        self.loaded_url = ""  # the link `source` came from
        self.job: DownloadJob | None = None
        self.busy = False
        self.download_after_fetch = False
        self.last_rate: float | None = None  # bytes/s of the last download
        self.last_output: str | None = None

        self._build_window()
        self.bus = EventBus(root, on_error=lambda e: self.progress.set_status(
            f"Unexpected error: {e}", ERROR))
        self.bus.subscribe(FetchSucceeded, self._on_fetched)
        self.bus.subscribe(FetchFailed, self._on_fetch_failed)
        self.bus.subscribe(ItemStarted, self._on_item_started)
        self.bus.subscribe(StatusChanged, lambda e: self.progress.set_status(e.text))
        self.bus.subscribe(DownloadFinished, self._on_download_finished)
        self.bus.every_tick(self._refresh_progress)
        root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ---------- layout ----------
    def _build_window(self) -> None:
        root = self.root
        root.title("YouTube Downloader")
        # Tall enough for a useful playlist list, but never taller than the screen.
        height = max(640, min(900, root.winfo_screenheight() - 110))
        root.geometry(f"820x{height}+80+40")
        root.minsize(680, 600)
        root.grid_columnconfigure(0, weight=1)

        self.header = Header(root)
        self.link_bar = LinkBar(root, on_fetch=self.fetch)
        self.media = MediaPanel(root, on_selection_change=self._update_estimate)
        self.options = OptionsPanel(root, on_quality_change=self._update_estimate,
                                    folder=default_download_dir())
        self.progress = ProgressPanel(root, on_download=self.start_download,
                                      on_cancel=self.cancel, on_open_folder=self.open_output)

        self.header.grid(row=0, column=0, sticky="ew", padx=24, pady=(20, 6))
        for row, panel in enumerate((self.link_bar, self.media, self.options), start=1):
            panel.grid(row=row, column=0, sticky="nsew", padx=24, pady=8)
        self.progress.grid(row=4, column=0, sticky="nsew", padx=24, pady=(8, 22))
        self.progress.set_status("Paste a YouTube link to start.")
        self._layout_for_list(False)
        self.link_bar.focus()

    def _layout_for_list(self, shows_list: bool) -> None:
        # Only a playlist's list should soak up spare height; otherwise the panels
        # stay compact and the extra room goes below them.
        self.root.grid_rowconfigure(2, weight=1 if shows_list else 0)
        self.root.grid_rowconfigure(5, weight=0 if shows_list else 1)

    def _set_busy(self, busy: bool, downloading: bool = False) -> None:
        self.busy = busy
        for panel in (self.link_bar, self.media, self.options):
            panel.set_enabled(not busy)
        self.progress.set_state(busy, downloading)

    # ---------- user actions ----------
    def fetch(self) -> None:
        if self.busy:
            return
        url = self.link_bar.url
        if not url:
            self.download_after_fetch = False
            self.progress.set_status("Paste a YouTube link first.", ERROR)
            return
        whole_playlist = False
        if LinkKind.of(url) is LinkKind.VIDEO_IN_PLAYLIST:
            answer = messagebox.askyesnocancel(
                "Playlist link",
                "This video is part of a playlist.\n\n"
                "Yes - load the whole playlist\nNo - just this video",
            )
            if answer is None:
                self.download_after_fetch = False
                return
            whole_playlist = answer
        self._set_busy(True)
        self.progress.set_status("Reading link…")
        self.progress.show_spinner("Reading link…")
        threading.Thread(target=self._fetch_in_background, args=(url, whole_playlist),
                         daemon=True).start()

    def _fetch_in_background(self, url: str, whole_playlist: bool) -> None:
        """Runs on a worker thread; reports back through the bus."""
        try:
            source = self.client.fetch(url, whole_playlist,
                                       on_status=lambda t: self.bus.post(StatusChanged(t)))
            self.bus.post(FetchSucceeded(url, source))
        except Exception as e:
            self.bus.post(FetchFailed(f"Couldn't read that link: {clean_error(e)}"))

    def start_download(self) -> None:
        if self.busy:
            return
        if self.source is None or self.link_bar.url != self.loaded_url:
            # Read the link first, then download straight away.
            self.download_after_fetch = True
            self.fetch()
            return
        folder = self.options.folder
        if not folder or not os.path.isdir(folder):
            self.progress.set_status("Choose a folder that exists to save into.", ERROR)
            return
        items = self.media.selected_items()
        if not items:
            self.progress.set_status("Tick at least one video to download.", ERROR)
            return

        self.job = DownloadJob(self.client, items, self.options.quality, folder,
                               subfolder=self.source.folder_name,
                               listener=BusListener(self.bus))
        self._set_busy(True, downloading=True)
        self.progress.begin(overall=self.source.selectable)
        self.progress.set_status("Starting…")
        self.job.start()

    def cancel(self) -> None:
        if self.job:
            self.job.cancel()
            self.progress.set_status("Cancelling…")

    def open_output(self) -> None:
        path = self.last_output or self.options.folder
        if path and os.path.isdir(path):
            open_folder(path)

    def _on_close(self) -> None:
        if self.job and not messagebox.askyesno(
            "Download in progress", "A download is still running. Stop it and quit?"
        ):
            return
        if self.job:
            self.job.cancel()
        self.root.destroy()

    # ---------- events from workers ----------
    def _on_fetched(self, event: FetchSucceeded) -> None:
        self.progress.stop_spinner()
        self.progress.hide()
        self._set_busy(False)
        self.source, self.loaded_url = event.source, event.url
        self.media.show(event.source)
        self.options.offer(event.source)
        self._layout_for_list(event.source.selectable)
        self.progress.set_status(
            "Tick the videos you want, choose a quality, then Download."
            if event.source.selectable else "Choose a quality and click Download.")
        self._update_estimate()
        if self.download_after_fetch:
            self.download_after_fetch = False
            self.root.after(50, self.start_download)

    def _on_fetch_failed(self, event: FetchFailed) -> None:
        self.progress.stop_spinner()
        self.progress.hide()
        self._set_busy(False)
        self.download_after_fetch = False
        self.progress.set_status(event.message, ERROR)

    def _on_item_started(self, event: ItemStarted) -> None:
        self.progress.item_started(event.index, event.count, event.title)

    def _on_download_finished(self, event: DownloadFinished) -> None:
        r = event.result
        self._refresh_progress()
        self.job = None
        self._set_busy(False)
        if r.rate:
            self.last_rate = r.rate
        self.last_output = r.outdir
        took = fmt_duration(r.elapsed)
        self.progress.finish(f"Finished in {took}")

        if r.cancelled:
            self.progress.set_status(f"Cancelled. {r.saved} of {r.count} saved; "
                                     "the unfinished file was removed.", ERROR)
        elif r.failures:
            self.progress.set_status(f"Saved {r.saved} of {r.count} in {took}. "
                                     f"{len(r.failures)} failed.", ERROR)
            lines = [f"• {shorten(t, 60)}\n   {shorten(m, 120)}" for t, m in r.failures[:8]]
            if len(r.failures) > 8:
                lines.append(f"…and {len(r.failures) - 8} more")
            messagebox.showwarning("Some videos failed", "\n\n".join(lines))
        else:
            what = "video" if r.count == 1 else f"all {r.count} videos"
            self.progress.set_status(f"Done! Saved {what} to {r.outdir}", SUCCESS)
        self._update_estimate()

    def _refresh_progress(self) -> None:
        if self.job:
            self.progress.show_progress(self.job.tracker.snapshot())

    # ---------- estimate ----------
    def _update_estimate(self) -> None:
        self.options.set_estimate(self._estimate_text())

    def _estimate_text(self) -> str:
        if self.source is None:
            return ""
        items = self.media.selected_items()
        if not items:
            return "Nothing selected yet."
        estimate = self.source.estimate_size(self.options.quality, items)
        if estimate is None:
            return "Size can't be estimated. Time left appears once the download starts."
        text = f"Estimated size: {'≈ ' if estimate.exact else 'about '}{fmt_bytes(estimate.size)}"
        if self.last_rate:
            return (text + f"  ·  about {fmt_duration(estimate.size / self.last_rate)} to "
                    f"download, going by your last download ({fmt_bytes(self.last_rate)}/s)")
        return text + "  ·  time left appears once the download starts"


def main() -> None:
    ctk.set_appearance_mode("system")
    ctk.set_default_color_theme("blue")
    root = ctk.CTk()
    DownloaderApp(root)
    root.mainloop()
