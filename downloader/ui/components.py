"""The window's panels.

Each panel is a frame that owns its widgets and offers a few methods to the
controller. Panels report user actions through callbacks and know nothing about
yt-dlp or threads.
"""

from __future__ import annotations

import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog
from typing import Callable

import customtkinter as ctk

from ..eta import ProgressSnapshot
from ..formatting import fmt_bytes, fmt_duration, fmt_length, joined, shorten
from ..models import MediaItem, MediaSource
from ..quality import BEST, Quality
from .theme import BADGE, MUTED, OUTLINE, font

Callback = Callable[[], None]


class Card(ctk.CTkFrame):
    """Rounded panel whose content stretches across column 0."""

    def __init__(self, master, **kwargs):
        super().__init__(master, corner_radius=14, **kwargs)
        self.grid_columnconfigure(0, weight=1)

    def set_enabled(self, enabled: bool) -> None:
        """Enable or disable the panel's controls while work is running."""


class Header(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(self, text="⬇", width=46, height=46, corner_radius=12, fg_color=BADGE,
                     text_color="white", font=font(22, True)
                     ).grid(row=0, column=0, rowspan=2, padx=(0, 12))
        ctk.CTkLabel(self, text="YouTube Downloader", font=font(22, True),
                     anchor="w").grid(row=0, column=1, sticky="w")
        ctk.CTkLabel(self, text="Videos and playlists to MP4 or MP3", text_color=MUTED,
                     anchor="w").grid(row=1, column=1, sticky="w")
        theme = ctk.CTkSegmentedButton(self, values=["System", "Light", "Dark"],
                                       command=lambda v: ctk.set_appearance_mode(v.lower()))
        theme.set("System")
        theme.grid(row=0, column=2, rowspan=2, sticky="e")


class LinkBar(Card):
    """Link entry with Paste and Fetch buttons."""

    def __init__(self, master, on_fetch: Callback):
        super().__init__(master)
        self._on_fetch = on_fetch
        self.entry = ctk.CTkEntry(self, height=42, font=font(14),
                                  placeholder_text="Paste a YouTube video or playlist link")
        self.entry.grid(row=0, column=0, sticky="ew", padx=(16, 8), pady=16)
        self.entry.bind("<Return>", lambda _e: on_fetch())
        ctk.CTkButton(self, text="Paste", width=80, height=42, command=self._paste,
                      **OUTLINE).grid(row=0, column=1, padx=(0, 8))
        self.fetch_btn = ctk.CTkButton(self, text="Fetch", width=100, height=42,
                                       font=font(14, True), command=on_fetch)
        self.fetch_btn.grid(row=0, column=2, padx=(0, 16))

    @property
    def url(self) -> str:
        return self.entry.get().strip()

    @url.setter
    def url(self, text: str) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, text)

    def focus(self) -> None:
        self.entry.focus_set()

    def set_enabled(self, enabled):
        self.fetch_btn.configure(state="normal" if enabled else "disabled")

    def _paste(self) -> None:
        try:
            text = self.clipboard_get().strip()
        except tk.TclError:
            text = ""
        if text:
            self.url = text
            self._on_fetch()


class PlaylistList(ctk.CTkFrame):
    """Tick-box list of a playlist's videos, with a selection summary."""

    ROW_BATCH = 40  # rows built per UI tick, so big playlists don't freeze the window
    TITLE_LIMIT = 72

    def __init__(self, master, on_change: Callback):
        super().__init__(master, fg_color="transparent")
        self._on_change = on_change
        self._items: list[MediaItem] = []
        self._vars: list[tk.BooleanVar] = []
        self._load_token = 0
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=6, pady=(0, 6))
        bar.grid_columnconfigure(0, weight=1)
        self.summary = ctk.CTkLabel(bar, text="", anchor="w")
        self.summary.grid(row=0, column=0, sticky="w")
        self.all_btn = ctk.CTkButton(bar, text="Select all", width=90, height=28,
                                     command=lambda: self.select_all(True), **OUTLINE)
        self.all_btn.grid(row=0, column=1, padx=(0, 6))
        self.none_btn = ctk.CTkButton(bar, text="Select none", width=90, height=28,
                                      command=lambda: self.select_all(False), **OUTLINE)
        self.none_btn.grid(row=0, column=2)

        # Explicit colour: this frame's parent is transparent, so CustomTkinter
        # can't pick the usual "box inside a card" shade by itself.
        self.rows = ctk.CTkScrollableFrame(
            self, corner_radius=10, height=180,
            fg_color=ctk.ThemeManager.theme["CTkFrame"]["top_fg_color"])
        self.rows.grid(row=1, column=0, sticky="nsew")
        self.rows.grid_columnconfigure(0, weight=1)

    def load(self, items: list[MediaItem]) -> None:
        for child in self.rows.winfo_children():
            child.destroy()
        self._items = items
        self._vars = [tk.BooleanVar(value=it.available) for it in items]
        self._load_token += 1
        self._add_rows(0, self._load_token)
        self._refresh_summary()

    def selected(self) -> list[MediaItem]:
        return [it for it, var in zip(self._items, self._vars) if var.get()]

    def select_all(self, value: bool) -> None:
        for it, var in zip(self._items, self._vars):
            if it.available:
                var.set(value)
        self._changed()

    def set_enabled(self, enabled: bool) -> None:
        for btn in (self.all_btn, self.none_btn):
            btn.configure(state="normal" if enabled else "disabled")

    def _changed(self) -> None:
        self._refresh_summary()
        self._on_change()

    def _refresh_summary(self) -> None:
        chosen = self.selected()
        length = sum(it.duration or 0 for it in chosen)
        self.summary.configure(text=joined(
            f"{len(chosen)} of {len(self._items)} selected",
            f"{fmt_duration(length)} of video" if length else None))

    def _add_rows(self, start: int, token: int) -> None:
        if token != self._load_token:
            return  # a newer playlist was loaded meanwhile
        width = len(str(max((it.index for it in self._items), default=1)))
        end = min(start + self.ROW_BATCH, len(self._items))
        for i in range(start, end):
            item = self._items[i]
            row = ctk.CTkFrame(self.rows, fg_color="transparent")
            row.grid(row=i, column=0, sticky="ew")
            row.grid_columnconfigure(0, weight=1)
            ctk.CTkCheckBox(
                row, text=f"{item.index:>{width}}.   {shorten(item.title, self.TITLE_LIMIT)}",
                variable=self._vars[i], command=self._changed, checkbox_width=18,
                checkbox_height=18, border_width=2,
                state="normal" if item.available else "disabled",
            ).grid(row=0, column=0, sticky="w", padx=6, pady=3)
            ctk.CTkLabel(row, text=fmt_length(item.duration), text_color=MUTED, width=64,
                         anchor="e").grid(row=0, column=1, padx=(8, 10))
        if end < len(self._items):
            self.after(1, lambda: self._add_rows(end, token))


class MediaPanel(Card):
    """Title and details of what was fetched, plus the list for a playlist."""

    def __init__(self, master, on_selection_change: Callback):
        super().__init__(master)
        self._source: MediaSource | None = None
        self.grid_rowconfigure(2, weight=1)
        self.title_label = ctk.CTkLabel(self, text="Nothing loaded yet", font=font(17, True),
                                        anchor="w", justify="left")
        self.title_label.grid(row=0, column=0, sticky="ew", padx=18, pady=(16, 2))
        self.details = ctk.CTkLabel(
            self, anchor="w", justify="left", text_color=MUTED,
            text="Paste a link and click Fetch. Playlists show every video so you can pick.")
        self.details.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 14))
        self.playlist = PlaylistList(self, on_change=on_selection_change)
        self.bind("<Configure>", lambda e: self._rewrap(e.width - 40))

    def show(self, source: MediaSource) -> None:
        self._source = source
        self.title_label.configure(text=source.title)
        self.details.configure(text=source.describe())
        if source.selectable:
            self.playlist.grid(row=2, column=0, sticky="nsew", padx=12, pady=(0, 12))
            self.playlist.load(source.items)
        else:
            self.playlist.grid_remove()

    def selected_items(self) -> list[MediaItem]:
        if self._source is None:
            return []
        return self.playlist.selected() if self._source.selectable else self._source.items

    def set_enabled(self, enabled):
        self.playlist.set_enabled(enabled)

    def _rewrap(self, width: int) -> None:
        for label in (self.title_label, self.details):
            label.configure(wraplength=max(width, 200))


class OptionsPanel(Card):
    """Quality menu, save folder and the size/time estimate."""

    def __init__(self, master, on_quality_change: Callback, folder: str):
        super().__init__(master)
        self._choices: dict[str, Quality] = {BEST.label: BEST}  # menu label -> quality
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(3, weight=1)
        top = {"pady": (16, 6)}
        ctk.CTkLabel(self, text="Quality").grid(row=0, column=0, padx=(18, 8), **top)
        self.quality_menu = ctk.CTkOptionMenu(self, values=[BEST.label], width=210,
                                              dynamic_resizing=False,
                                              command=lambda _v: on_quality_change())
        self.quality_menu.grid(row=0, column=1, sticky="w", **top)
        ctk.CTkLabel(self, text="Save to").grid(row=0, column=2, padx=(20, 8), **top)
        self.folder_entry = ctk.CTkEntry(self)
        self.folder_entry.insert(0, folder)
        self.folder_entry.grid(row=0, column=3, sticky="ew", **top)
        self.browse_btn = ctk.CTkButton(self, text="Browse…", width=90, command=self._browse,
                                        **OUTLINE)
        self.browse_btn.grid(row=0, column=4, padx=(8, 18), **top)
        self.estimate = ctk.CTkLabel(self, text="", text_color=MUTED, anchor="w",
                                     justify="left")
        self.estimate.grid(row=1, column=0, columnspan=5, sticky="ew", padx=18, pady=(0, 14))

    @property
    def quality(self) -> Quality:
        return self._choices.get(self.quality_menu.get(), BEST)

    @property
    def folder(self) -> str:
        return self.folder_entry.get().strip()

    def offer(self, source: MediaSource) -> None:
        """Fill the menu with the source's qualities, keeping the current one if offered."""
        current = self.quality
        self._choices = {source.menu_label(q): q for q in source.qualities}
        self.quality_menu.configure(values=list(self._choices))
        keep = current if current in source.qualities else source.default_quality
        self.quality_menu.set(source.menu_label(keep))

    def set_estimate(self, text: str) -> None:
        self.estimate.configure(text=text)

    def set_enabled(self, enabled):
        state = "normal" if enabled else "disabled"
        self.quality_menu.configure(state=state)
        self.browse_btn.configure(state=state)

    def _browse(self) -> None:
        folder = filedialog.askdirectory(initialdir=self.folder or None)
        if folder:
            self.folder_entry.delete(0, "end")
            self.folder_entry.insert(0, folder)


class ProgressPanel(Card):
    """Download / Cancel / Open folder, the progress bars and the status line."""

    def __init__(self, master, on_download: Callback, on_cancel: Callback,
                 on_open_folder: Callback):
        super().__init__(master)
        self._on_cancel = on_cancel

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=0, column=0, columnspan=2, sticky="ew", padx=18, pady=(16, 12))
        buttons.grid_columnconfigure(0, weight=1)
        self.download_btn = ctk.CTkButton(buttons, text="Download", height=46,
                                          font=font(16, True), command=on_download)
        self.download_btn.grid(row=0, column=0, sticky="ew")
        self.cancel_btn = ctk.CTkButton(buttons, text="Cancel", width=100, height=46,
                                        state="disabled", command=self._cancel_pressed,
                                        **OUTLINE)
        self.cancel_btn.grid(row=0, column=1, padx=(8, 0))
        ctk.CTkButton(buttons, text="Open folder", width=120, height=46,
                      command=on_open_folder, **OUTLINE).grid(row=0, column=2, padx=(8, 0))

        # Hidden until something is fetched or downloaded, so a playlist's list
        # gets the room before then.
        self.area = ctk.CTkFrame(self, fg_color="transparent")
        self.area.grid_columnconfigure(0, weight=1)
        self.current_label = ctk.CTkLabel(self.area, text="", anchor="w")
        self.current_label.grid(row=0, column=0, sticky="ew")
        self.current_pct = ctk.CTkLabel(self.area, text="", anchor="e", text_color=MUTED)
        self.current_pct.grid(row=0, column=1, sticky="e")
        self.current_bar = ctk.CTkProgressBar(self.area, height=10)
        self.current_bar.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(2, 10))
        self.overall_label = ctk.CTkLabel(self.area, text="Whole playlist", anchor="w")
        self.overall_pct = ctk.CTkLabel(self.area, text="", anchor="e", text_color=MUTED)
        self.overall_bar = ctk.CTkProgressBar(self.area, height=10)
        self.stats = ctk.CTkLabel(self.area, text="", anchor="w", font=font(13, True))
        self.stats.grid(row=4, column=0, columnspan=2, sticky="ew")
        self.current_bar.set(0)
        self.overall_bar.set(0)

        self.status = ctk.CTkLabel(self, text="", anchor="w", justify="left", text_color=MUTED)
        self.status.grid(row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 14))

    # ----- state -----
    def set_state(self, busy: bool, downloading: bool = False) -> None:
        self.download_btn.configure(state="disabled" if busy else "normal")
        self.cancel_btn.configure(state="normal" if downloading else "disabled")

    def set_status(self, text: str, color=MUTED) -> None:
        self.status.configure(text=text, text_color=color)

    # ----- reading a link -----
    def show_spinner(self, text: str) -> None:
        self._show_area(overall=False)
        self.current_label.configure(text=text)
        self.current_pct.configure(text="")
        self.stats.configure(text="")
        self.current_bar.configure(mode="indeterminate")
        self.current_bar.start()

    def stop_spinner(self) -> None:
        self.current_bar.stop()
        self.current_bar.configure(mode="determinate")
        self.current_bar.set(0)

    def hide(self) -> None:
        self.area.grid_remove()

    # ----- downloading -----
    def begin(self, overall: bool) -> None:
        """Reset for a new download; `overall` adds the whole-playlist bar."""
        self._show_area(overall)
        self.current_label.configure(text="Starting…")
        for pct in (self.current_pct, self.overall_pct):
            pct.configure(text="")
        self.current_bar.set(0)
        self.overall_bar.set(0)
        self.stats.configure(text="Estimating time left…")

    def item_started(self, index: int, count: int, title: str) -> None:
        prefix = f"Video {index + 1} of {count}:  " if count > 1 else ""
        self.current_label.configure(text=prefix + shorten(title, 70))

    def show_progress(self, p: ProgressSnapshot) -> None:
        self.current_bar.set(p.item_fraction)
        self.current_pct.configure(text=f"{p.item_fraction * 100:.0f}%")
        self.overall_bar.set(p.overall_fraction)
        self.overall_pct.configure(
            text=joined(f"{p.completed} of {p.count} done", f"{p.overall_fraction * 100:.0f}%"))
        parts = []
        if p.eta is not None:
            finish = datetime.now() + timedelta(seconds=p.eta)
            parts += [f"{fmt_duration(p.eta)} left", f"done around {finish:%H:%M}"]
        else:
            parts.append("Estimating time left…")
        if p.speed:
            parts.append(f"{fmt_bytes(p.speed)}/s")
        parts.append(f"{fmt_duration(p.elapsed)} elapsed")
        self.stats.configure(text="   ·   ".join(parts))

    def finish(self, text: str) -> None:
        self.stats.configure(text=text)

    def _cancel_pressed(self) -> None:
        self.cancel_btn.configure(state="disabled")
        self._on_cancel()

    def _show_area(self, overall: bool) -> None:
        self.area.grid(row=1, column=0, columnspan=2, sticky="ew", padx=18)
        if overall:
            self.overall_label.grid(row=2, column=0, sticky="ew")
            self.overall_pct.grid(row=2, column=1, sticky="e")
            self.overall_bar.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(2, 10))
        else:
            for w in (self.overall_label, self.overall_pct, self.overall_bar):
                w.grid_remove()
