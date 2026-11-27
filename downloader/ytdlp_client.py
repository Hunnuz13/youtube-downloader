"""Reading YouTube links through yt-dlp."""

from __future__ import annotations

from enum import Enum
from typing import Callable
from urllib.parse import parse_qs, urlparse

import yt_dlp

from .models import MediaItem, MediaSource, Playlist, Video
from .quality import PLAYLIST_QUALITIES, Quality, video_qualities

UNAVAILABLE_TITLES = frozenset({"[Private video]", "[Deleted video]", "[Unavailable video]"})
UNAVAILABLE_STATES = frozenset({"private", "needs_auth", "subscriber_only", "premium_only"})
NETWORK_HINTS = ("timed out", "timeout", "connection", "network", "temporarily",
                 "reset by peer", "incompleteread", "http error 5", "unable to download",
                 "eof occurred")


class QuietLogger:
    """Keeps yt-dlp silent; errors still reach the app as exceptions."""

    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


def clean_error(err: Exception) -> str:
    msg = str(err).strip()
    return msg[len("ERROR: "):] if msg.startswith("ERROR: ") else msg


def is_network_error(err: Exception) -> bool:
    """True for errors worth retrying (as opposed to private or removed videos)."""
    msg = str(err).lower()
    return any(hint in msg for hint in NETWORK_HINTS)


def find_ffmpeg() -> str | None:
    """The ffmpeg bundled with imageio-ffmpeg, or None to use one on the PATH."""
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


class LinkKind(Enum):
    VIDEO = "video"
    PLAYLIST = "playlist"
    VIDEO_IN_PLAYLIST = "video in playlist"  # a video opened from inside a playlist

    @classmethod
    def of(cls, url: str) -> "LinkKind":
        parsed = urlparse(url if "://" in url else "https://" + url)
        query = parse_qs(parsed.query)
        has_list = "list" in query
        has_video = (
            "v" in query
            or parsed.netloc.lower().endswith("youtu.be")
            or parsed.path.startswith(("/shorts/", "/live/", "/embed/"))
        )
        if has_list and has_video:
            return cls.VIDEO_IN_PLAYLIST
        return cls.PLAYLIST if has_list else cls.VIDEO


class YouTubeClient:
    """Creates configured yt-dlp instances and turns links into MediaSources."""

    def __init__(self, ffmpeg_path: str | None = None):
        self.ffmpeg_path = ffmpeg_path or find_ffmpeg()
        self._logger = QuietLogger()

    def open(self, **options) -> yt_dlp.YoutubeDL:
        """A silent yt-dlp instance with `options`; use it as a context manager."""
        opts = {"quiet": True, "no_warnings": True, "logger": self._logger, **options}
        if self.ffmpeg_path:
            opts.setdefault("ffmpeg_location", self.ffmpeg_path)
        return yt_dlp.YoutubeDL(opts)

    # ----- fetching -----
    def fetch(self, url: str, whole_playlist: bool = False,
              on_status: Callable[[str], None] | None = None) -> MediaSource:
        """Read a link. `whole_playlist` matters only for a video inside a playlist."""
        with self.open(noplaylist=not whole_playlist, extract_flat="in_playlist") as ydl:
            info = ydl.extract_info(url, download=False)
        if info.get("_type") in ("playlist", "multi_video"):
            return self._playlist_from(url, info, on_status)
        return self._video_from(url, info)

    def _playlist_from(self, url, info, on_status) -> Playlist:
        items = []
        for n, entry in enumerate(info.get("entries") or [], start=1):
            link = entry and (entry.get("webpage_url") or entry.get("url"))
            if not link:
                continue
            title = entry.get("title") or entry.get("id") or "Untitled"
            available = (title not in UNAVAILABLE_TITLES
                         and entry.get("availability") not in UNAVAILABLE_STATES)
            items.append(MediaItem(url=link, title=title, duration=entry.get("duration"),
                                   index=n, available=available))
        if not items:
            raise ValueError("this playlist has no videos")
        if on_status:
            on_status(f"Found {len(items)} videos. Measuring sizes…")
        return Playlist(url, info.get("title") or "Playlist",
                        info.get("uploader") or info.get("channel"),
                        items, self.measure_rates(items))

    def _video_from(self, url, info) -> Video:
        heights = [f["height"] for f in info.get("formats", [])
                   if f.get("height") and f.get("vcodec") != "none"]
        qualities = video_qualities(heights)
        return Video(
            url, info.get("title") or "Untitled", info.get("uploader") or info.get("channel"),
            info.get("duration"), watch_url=info.get("webpage_url") or url,
            sizes={q: self.estimate_size(info, q) for q in qualities},
        )

    # ----- size estimates -----
    def estimate_size(self, info: dict, quality: Quality) -> float | None:
        """Size of the file `quality` would produce, from the video's format list."""
        try:
            return quality.estimate_size(info.get("duration"),
                                         lambda opts: self._select_formats(info, opts))
        except Exception:
            return None

    def _select_formats(self, info: dict, format_options: dict) -> list[dict]:
        """Run yt-dlp's own format choice offline, without downloading."""
        probe = {k: v for k, v in info.items()
                 if k not in ("requested_formats", "requested_downloads", "format_id",
                              "filesize", "filesize_approx")}
        with self.open(**format_options) as ydl:
            chosen = ydl.process_ie_result(probe, download=False)
        return chosen.get("requested_formats") or [chosen]

    def measure_rates(self, items: list[MediaItem]) -> dict[Quality, float]:
        """Bytes per second of video for each playlist quality, from one sample video.

        Returns {} if no sample can be read; sizes then fall back to typical bitrates.
        """
        sample = next((it for it in items if it.available and it.duration), None)
        if sample is None:
            return {}
        try:
            with self.open(noplaylist=True) as ydl:
                info = ydl.extract_info(sample.url, download=False)
        except Exception:
            return {}
        length = info.get("duration") or sample.duration
        rates = {}
        for quality in PLAYLIST_QUALITIES:
            size = self.estimate_size(info, quality)
            if size:
                rates[quality] = size / length
        return rates
