"""BTCUSDT price stream from the official Binance websocket.

Uses the public @trade stream: every executed trade carries the exchange
event time, which feeds both the price model and the clock-skew monitor.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Awaitable, Callable

from ..models import PriceTick
from .base import ReconnectingFeed

log = logging.getLogger(__name__)

TickCallback = Callable[[PriceTick], Awaitable[None]]


class BinanceTradeFeed(ReconnectingFeed):
    def __init__(
        self,
        ws_base_url: str,
        symbol: str,
        on_tick: TickCallback,
    ) -> None:
        stream = f"{symbol.lower()}@trade"
        super().__init__(name="binance", url=f"{ws_base_url}/{stream}")
        self.on_tick = on_tick

    async def _session(self, ws) -> None:
        async for raw in ws:
            ts_local = time.time()
            msg = json.loads(raw)
            if msg.get("e") != "trade":
                continue
            tick = PriceTick(
                ts_local=ts_local,
                ts_exchange=msg["E"] / 1000.0,
                price=float(msg["p"]),
                source="binance",
            )
            await self.on_tick(tick)
