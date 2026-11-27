"""What a fetched link turns into: one Video or a Playlist of items.

Both are MediaSource objects, so the UI treats them the same way and lets each
one decide how to describe itself, which qualities it offers and how big a
download will be.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Sequence

from .formatting import fmt_bytes, fmt_duration, fmt_length, joined
from .quality import DEFAULT_PLAYLIST_QUALITY, PLAYLIST_QUALITIES, Quality


@dataclass
class MediaItem:
    """One downloadable video."""

    url: str
    title: str
    duration: float | None = None
    index: int = 1  # position in its playlist
    available: bool = True  # False for private or deleted playlist entries


@dataclass(frozen=True)
class SizeEstimate:
    size: float
    exact: bool  # False when predicted from other videos or typical bitrates


class MediaSource(ABC):
    """Something the user fetched."""

    selectable = False  # can the user tick individual items?

    def __init__(self, url: str, title: str, uploader: str | None):
        self.url = url  # the link as the user typed it
        self.title = title
        self.uploader = uploader

    @property
    @abstractmethod
    def items(self) -> list[MediaItem]: ...

    @property
    @abstractmethod
    def qualities(self) -> Sequence[Quality]: ...

    @property
    def default_quality(self) -> Quality:
        return self.qualities[0]

    @property
    def folder_name(self) -> str | None:
        """Subfolder to save into, or None to save straight into the chosen folder."""
        return None

    @abstractmethod
    def describe(self) -> str:
        """One line of details shown under the title."""

    @abstractmethod
    def estimate_size(self, quality: Quality, items: list[MediaItem]) -> SizeEstimate | None:
        """Expected download size for `items` at `quality`, if it can be told."""

    def menu_label(self, quality: Quality) -> str:
        return quality.label


class Video(MediaSource):
    def __init__(self, url: str, title: str, uploader: str | None, duration: float | None,
                 watch_url: str, sizes: dict[Quality, float | None]):
        super().__init__(url, title, uploader)
        self.duration = duration
        self.sizes = sizes  # quality -> bytes, worked out from the video's real formats
        self._items = [MediaItem(url=watch_url, title=title, duration=duration)]

    @property
    def items(self):
        return self._items

    @property
    def qualities(self):
        return list(self.sizes)

    def describe(self):
        return joined("Video", self.uploader, fmt_length(self.duration))

    def estimate_size(self, quality, items):
        size = self.sizes.get(quality)
        return SizeEstimate(size, exact=True) if size else None

    def menu_label(self, quality):
        size = self.sizes.get(quality)
        return f"{quality.label}  ·  ≈ {fmt_bytes(size)}" if size else quality.label


class Playlist(MediaSource):
    selectable = True

    def __init__(self, url: str, title: str, uploader: str | None, items: list[MediaItem],
                 rates: dict[Quality, float]):
        super().__init__(url, title, uploader)
        self._items = items
        self.rates = rates  # quality -> bytes per second of video, measured on one video

    @property
    def items(self):
        return self._items

    @property
    def qualities(self):
        return PLAYLIST_QUALITIES

    @property
    def default_quality(self):
        return DEFAULT_PLAYLIST_QUALITY

    @property
    def folder_name(self):
        return self.title

    @property
    def total_length(self) -> float:
        return sum(it.duration or 0 for it in self._items)

    def describe(self):
        unavailable = sum(not it.available for it in self._items)
        return joined(
            "Playlist", self.uploader, f"{len(self._items)} videos",
            fmt_duration(self.total_length) if self.total_length else None,
            f"{unavailable} unavailable" if unavailable else None,
        )

    def estimate_size(self, quality, items):
        # Videos in one playlist are usually alike, so the rate measured on one of
        # them predicts the rest far better than generic bitrates.
        length = sum(it.duration or 0 for it in items)
        rate = self.rates.get(quality) or quality.typical_bytes_per_sec()
        return SizeEstimate(length * rate, exact=False) if rate and length else None
