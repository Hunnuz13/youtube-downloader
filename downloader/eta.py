"""Progress and time-left estimate for a download job."""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressSnapshot:
    item_fraction: float  # 0..1 of the current video
    overall_fraction: float  # 0..1 of the whole job
    speed: float | None  # bytes per second, smoothed
    eta: float | None  # seconds left, None while still unknown
    elapsed: float
    completed: int  # videos finished (saved or failed)
    count: int


class EtaTracker:
    """Progress and time left for a whole job (one video or many).

    Each video counts in proportion to its length, so a 40-minute video weighs more
    than a 3-minute one. Time left = bytes still to fetch / current speed, where
    videos not started yet are predicted from the bytes per second of video seen
    so far, plus the average time spent reading and merging/converting each video.

    Written from the download thread, read by the UI thread.
    """

    DEFAULT_OVERHEAD = 3.0  # seconds per video, until one has been measured

    def __init__(self, durations: list[float | None]):
        known = [d for d in durations if d]
        fallback = sum(known) / len(known) if known else 60.0
        self.weights = [float(d) if d else fallback for d in durations]
        self.total_weight = sum(self.weights) or 1.0
        self.count = len(durations)
        self.started = time.monotonic()
        self._lock = threading.Lock()
        self._index = 0
        self._open = False  # a video is in progress
        self._completed = 0
        self._done_weight = 0.0
        self._item_done = 0
        self._item_total = 0
        self._speed: float | None = None
        self._bytes_seen = 0.0
        self._media_seen = 0.0
        self._overheads: list[float] = []
        self._item_started = 0.0
        self._first_byte_at: float | None = None
        self._downloaded_at: float | None = None

    # ----- called by the download thread -----
    def start_item(self, i: int) -> None:
        with self._lock:
            self._index, self._open = i, True
            self._item_done = self._item_total = 0
            self._item_started = time.monotonic()
            self._first_byte_at = self._downloaded_at = None

    def update(self, done: int, total: int, speed: float | None) -> None:
        with self._lock:
            if self._first_byte_at is None:
                self._first_byte_at = time.monotonic()
            self._item_done, self._item_total = done, max(total, done)
            if speed:
                self._speed = speed if self._speed is None else 0.2 * speed + 0.8 * self._speed

    def downloads_finished(self) -> None:
        """All parts of the current video are in; merging/converting comes next."""
        with self._lock:
            self._downloaded_at = time.monotonic()

    def finish_item(self, ok: bool) -> None:
        with self._lock:
            now = time.monotonic()
            if ok and self._item_total:
                self._bytes_seen += self._item_total
                self._media_seen += self.weights[self._index]
            if ok and self._first_byte_at and self._downloaded_at:
                self._overheads.append((self._first_byte_at - self._item_started)
                                       + (now - self._downloaded_at))
            self._done_weight += self.weights[self._index]
            self._completed += 1
            self._open = False
            self._item_done = self._item_total = 0

    # ----- read by anyone -----
    def average_rate(self) -> float | None:
        """Bytes saved per second of wall-clock time, overheads included."""
        elapsed = time.monotonic() - self.started
        return self._bytes_seen / elapsed if self._bytes_seen and elapsed > 1 else None

    def snapshot(self) -> ProgressSnapshot:
        with self._lock:
            w = self.weights[self._index] if self._open else 0.0
            if self._downloaded_at:
                item_frac = 1.0
            elif self._item_total:
                item_frac = min(self._item_done / self._item_total, 1.0)
            else:
                item_frac = 0.0
            overall = min((self._done_weight + w * item_frac) / self.total_weight, 1.0)
            elapsed = time.monotonic() - self.started
            return ProgressSnapshot(
                item_fraction=item_frac, overall_fraction=overall, speed=self._speed,
                eta=self._eta(w, overall, elapsed), elapsed=elapsed,
                completed=self._completed, count=self.count,
            )

    def _eta(self, w: float, overall: float, elapsed: float) -> float | None:
        bytes_seen = self._bytes_seen + (self._item_total if self._open else 0)
        media_seen = self._media_seen + (w if self._open and self._item_total else 0)
        if self._speed and media_seen:
            per_media_sec = bytes_seen / media_seen
            rest = self.total_weight - self._done_weight - w
            if not self._open:
                current = 0.0
            elif self._item_total:
                current = self._item_total - self._item_done
            else:  # current video is still being read: predict its size
                current = w * per_media_sec
            overhead = (sum(self._overheads) / len(self._overheads)
                        if self._overheads else self.DEFAULT_OVERHEAD)
            left = self.count - self._completed
            if self._open and self._first_byte_at:
                left -= 0.5  # this video's info is already read
            return (current + rest * per_media_sec) / self._speed + overhead * max(left, 0)
        if overall > 0.03:
            return elapsed * (1 - overall) / overall
        return None
