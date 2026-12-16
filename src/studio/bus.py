"""In-process event bus: services (often on worker threads) publish, WebSocket clients subscribe.

Every message is {"topic": str, "data": any}. Topics used:
  tests            test-run output and results
  robot            robot state at ~30 Hz
  tutor:<conv_id>  tutor stream events
  files            changed repo files (notes, results)
"""
from __future__ import annotations

import asyncio
import json
import threading


class EventBus:
    def __init__(self) -> None:
        self._clients: set[asyncio.Queue] = set()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._lock = threading.Lock()

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def subscribe(self, maxsize: int = 1000) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=maxsize)
        with self._lock:
            self._clients.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        with self._lock:
            self._clients.discard(q)

    def publish(self, topic: str, data) -> None:
        """Thread-safe. Drops the message for a client whose queue is full (slow tab)."""
        msg = json.dumps({"topic": topic, "data": data}, default=str)
        loop = self._loop
        if loop is None or loop.is_closed():
            return
        with self._lock:
            clients = list(self._clients)
        for q in clients:
            loop.call_soon_threadsafe(_put_nowait, q, msg)


def _put_nowait(q: asyncio.Queue, msg: str) -> None:
    try:
        q.put_nowait(msg)
    except asyncio.QueueFull:
        pass
