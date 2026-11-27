"""Messages from background threads to the window.

Tk may only be touched from its own thread, so workers `post()` events and the
EventBus delivers them to subscribed handlers on the Tk thread.
"""

from __future__ import annotations

import queue
from dataclasses import dataclass
from typing import Callable

from ..download import DownloadListener, DownloadResult
from ..models import MediaItem, MediaSource


@dataclass(frozen=True)
class FetchSucceeded:
    url: str
    source: MediaSource


@dataclass(frozen=True)
class FetchFailed:
    message: str


@dataclass(frozen=True)
class ItemStarted:
    index: int
    count: int
    title: str


@dataclass(frozen=True)
class StatusChanged:
    text: str


@dataclass(frozen=True)
class DownloadFinished:
    result: DownloadResult


class EventBus:
    def __init__(self, root, interval_ms: int = 150,
                 on_error: Callable[[Exception], None] | None = None):
        self._root = root
        self._interval = interval_ms
        self._on_error = on_error
        self._queue: "queue.Queue[object]" = queue.Queue()
        self._handlers: dict[type, Callable] = {}
        self._tickers: list[Callable[[], None]] = []
        root.after(interval_ms, self._pump)

    def subscribe(self, event_type: type, handler: Callable) -> None:
        self._handlers[event_type] = handler

    def every_tick(self, callback: Callable[[], None]) -> None:
        """Run `callback` on the Tk thread after each batch of events."""
        self._tickers.append(callback)

    def post(self, event: object) -> None:
        """Safe to call from any thread."""
        self._queue.put(event)

    def _pump(self) -> None:
        try:
            while True:
                event = self._queue.get_nowait()
                handler = self._handlers.get(type(event))
                if handler:
                    self._guard(handler, event)
        except queue.Empty:
            pass
        for tick in self._tickers:
            self._guard(tick)
        self._root.after(self._interval, self._pump)

    def _guard(self, fn: Callable, *args) -> None:
        try:
            fn(*args)
        except Exception as e:  # one bad handler must not stop the loop
            if self._on_error:
                self._on_error(e)


class BusListener(DownloadListener):
    """Forwards a DownloadJob's reports to the window through the bus."""

    def __init__(self, bus: EventBus):
        self._bus = bus

    def item_started(self, index: int, count: int, item: MediaItem) -> None:
        self._bus.post(ItemStarted(index, count, item.title))

    def status(self, text: str) -> None:
        self._bus.post(StatusChanged(text))

    def finished(self, result: DownloadResult) -> None:
        self._bus.post(DownloadFinished(result))
