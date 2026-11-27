"""Turning numbers into short, human-friendly text."""

from __future__ import annotations


def fmt_duration(seconds: float | None) -> str:
    """Time span: '1h 05m', '4m 12s', '9s'."""
    if seconds is None:
        return "-"
    s = max(0, int(round(seconds)))
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    if h:
        return f"{h}h {m:02d}m"
    if m:
        return f"{m}m {sec:02d}s"
    return f"{sec}s"


def fmt_length(seconds: float | None) -> str:
    """Video length the way a player shows it: '1:02:03' or '4:05'."""
    if not seconds:
        return ""
    s = int(seconds)
    h, rem = divmod(s, 3600)
    m, sec = divmod(rem, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def fmt_bytes(n: float | None) -> str:
    """File size in decimal units, as macOS Finder shows them."""
    if not n:
        return "-"
    n = float(n)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1000
    return ""


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1] + "…"


def joined(*parts: str | None) -> str:
    """'a  ·  b  ·  c', skipping empty parts."""
    return "  ·  ".join(p for p in parts if p)
