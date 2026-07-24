"""Reconnecting websocket consumer with exponential backoff."""

from __future__ import annotations

import asyncio
import logging
import random

log = logging.getLogger(__name__)


class ReconnectingFeed:
    """Runs a websocket session in a loop, reconnecting on any failure.

    Subclasses implement ``_session(ws)`` to subscribe and consume messages.
    """

    def __init__(
        self,
        name: str,
        url: str,
        base_backoff: float = 1.0,
        max_backoff: float = 60.0,
    ) -> None:
        self.name = name
        self.url = url
        self.base_backoff = base_backoff
        self.max_backoff = max_backoff
        self._stopped = asyncio.Event()

    def stop(self) -> None:
        self._stopped.set()

    async def _session(self, ws) -> None:  # pragma: no cover - abstract
        raise NotImplementedError

    async def run(self) -> None:
        import websockets

        backoff = self.base_backoff
        while not self._stopped.is_set():
            try:
                async with websockets.connect(
                    self.url, ping_interval=20, ping_timeout=20
                ) as ws:
                    log.info("%s: connected to %s", self.name, self.url)
                    backoff = self.base_backoff  # healthy connection resets it
                    await self._session(ws)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.warning("%s: connection error: %s", self.name, exc)
            if self._stopped.is_set():
                break
            delay = backoff * (0.5 + random.random())  # jitter
            log.info("%s: reconnecting in %.1fs", self.name, delay)
            try:
                await asyncio.wait_for(self._stopped.wait(), timeout=delay)
            except asyncio.TimeoutError:
                pass
            backoff = min(backoff * 2, self.max_backoff)
