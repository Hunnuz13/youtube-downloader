"""Quality choices.

Each kind of quality knows its own yt-dlp options and how to estimate the size
it will produce, so the rest of the app never branches on quality names.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Callable, Iterable, Optional

MP3_KBPS = 192

# Typical YouTube bitrates (video + audio, megabits per second) for the H.264-first
# formats VideoQuality picks. Fallback for a playlist's size when no sample video
# could be measured.
TYPICAL_MBPS = {2160: 16.0, 1440: 7.0, 1080: 2.6, 720: 1.4, 480: 0.7, 360: 0.4}

# Given yt-dlp format options, returns the formats yt-dlp would download.
FormatSelector = Callable[[dict], list]


class Quality(ABC):
    """One entry in the Quality menu."""

    @property
    @abstractmethod
    def label(self) -> str:
        """Text shown in the menu."""

    @abstractmethod
    def ydl_options(self) -> dict:
        """yt-dlp options that pick the formats for this quality."""

    @abstractmethod
    def estimate_size(self, duration: float | None,
                      select_formats: FormatSelector) -> float | None:
        """Size in bytes of the file this quality produces for one video."""

    def typical_bytes_per_sec(self) -> float | None:
        """Rough bytes per second of video, when nothing better is known."""
        return None

    def __str__(self) -> str:
        return self.label


@dataclass(frozen=True)
class VideoQuality(Quality):
    """An MP4 up to `max_height` pixels tall; None means the best available."""

    max_height: Optional[int] = None

    @property
    def label(self) -> str:
        return f"{self.max_height}p" if self.max_height else "Best available"

    def ydl_options(self) -> dict:
        h = self.max_height
        limit = f"[height<={h}]" if h else ""
        return {
            "format": f"bv*{limit}+ba/b{limit}/bv*+ba/b",
            # Resolution first, then prefer H.264 video + AAC audio so the MP4 plays
            # everywhere (QuickTime, Windows Media Player). YouTube only offers VP9/AV1
            # above 1080p, so those are used when nothing else exists at that size.
            "format_sort": [f"res:{h}" if h else "res", "vcodec:h264", "acodec:aac"],
            "merge_output_format": "mp4",
        }

    def estimate_size(self, duration, select_formats):
        parts = select_formats(self.ydl_options())
        total = sum(p.get("filesize") or p.get("filesize_approx") or 0 for p in parts)
        return total or None

    def typical_bytes_per_sec(self):
        mbps = TYPICAL_MBPS.get(self.max_height)
        return mbps * 1e6 / 8 if mbps else None


@dataclass(frozen=True)
class AudioOnlyQuality(Quality):
    """The soundtrack only, converted to MP3."""

    kbps: int = MP3_KBPS

    @property
    def label(self) -> str:
        return "Audio only (MP3)"

    def ydl_options(self) -> dict:
        return {
            "format": "bestaudio/best",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3",
                                "preferredquality": str(self.kbps)}],
        }

    def estimate_size(self, duration, select_formats):
        # The MP3's size depends only on its bitrate, not on what YouTube serves.
        return duration * self.typical_bytes_per_sec() if duration else None

    def typical_bytes_per_sec(self):
        return self.kbps * 1000 / 8


BEST = VideoQuality()
AUDIO_ONLY = AudioOnlyQuality()
PLAYLIST_QUALITIES: tuple[Quality, ...] = (
    BEST, *(VideoQuality(h) for h in (2160, 1440, 1080, 720, 480, 360)), AUDIO_ONLY,
)
DEFAULT_PLAYLIST_QUALITY = VideoQuality(1080)


def video_qualities(heights: Iterable[int]) -> list[Quality]:
    """Menu for one video: best, each height it really has (tallest first), audio."""
    return [BEST, *(VideoQuality(h) for h in sorted(set(heights), reverse=True)), AUDIO_ONLY]
