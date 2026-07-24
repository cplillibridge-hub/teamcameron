"""Polymarket market discovery (Gamma REST API) and order-book stream
(CLOB market websocket).

Discovery pulls active markets matching the configured search terms
(e.g. "Bitcoin Up or Down"), extracts the two outcome token ids, the
expiry, and — critically — the verbatim resolution rules. The rules text,
not the latest BTC print, decides whether a contract wins; it is recorded
with every market so research results can be audited against it.
"""

from __future__ import annotations

import json
import logging
import re
import time
from datetime import datetime, timezone
from typing import Awaitable, Callable

import aiohttp

from ..models import BookLevel, BookSnapshot, MarketInfo
from .base import ReconnectingFeed

log = logging.getLogger(__name__)

BookCallback = Callable[[BookSnapshot], Awaitable[None]]


def _parse_iso(ts: str) -> float:
    return datetime.fromisoformat(ts.replace("Z", "+00:00")).timestamp()


def parse_gamma_market(raw: dict) -> MarketInfo | None:
    """Convert one Gamma API market object into MarketInfo, or None if it
    lacks anything we need (we never guess missing fields)."""
    try:
        token_ids = raw.get("clobTokenIds")
        if isinstance(token_ids, str):
            token_ids = json.loads(token_ids)
        if not token_ids or len(token_ids) != 2:
            return None
        outcomes = raw.get("outcomes")
        if isinstance(outcomes, str):
            outcomes = json.loads(outcomes)
        if not outcomes or len(outcomes) != 2:
            return None
        # Map outcome labels to tokens; "Up"/"Yes" is the yes side.
        pairs = list(zip(outcomes, token_ids))
        yes = next((t for o, t in pairs if o.lower() in ("up", "yes")), None)
        no = next((t for o, t in pairs if o.lower() in ("down", "no")), None)
        if yes is None or no is None:
            return None
        end = raw.get("endDate")
        start = raw.get("startDate") or raw.get("eventStartTime")
        if not end:
            return None
        description = raw.get("description") or ""
        return MarketInfo(
            market_id=raw.get("conditionId") or raw.get("id"),
            question=raw.get("question", ""),
            yes_token_id=yes,
            no_token_id=no,
            open_ts=_parse_iso(start) if start else 0.0,
            expiry_ts=_parse_iso(end),
            opening_price=_extract_opening_price(description),
            resolution_rules=description,
            fee_bps=float(raw.get("takerBaseFee") or 0.0),
        )
    except (KeyError, ValueError, TypeError) as exc:
        log.debug("skipping unparseable market: %s", exc)
        return None


_PRICE_RE = re.compile(r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)")


def _extract_opening_price(description: str) -> float | None:
    """Best-effort opening/strike price from the rules text. None if absent —
    callers must then wait to observe it rather than assume."""
    m = _PRICE_RE.search(description)
    if not m:
        return None
    try:
        return float(m.group(1).replace(",", ""))
    except ValueError:
        return None


class GammaClient:
    def __init__(self, base_url: str, search_terms: tuple[str, ...]) -> None:
        self.base_url = base_url.rstrip("/")
        self.search_terms = tuple(t.lower() for t in search_terms)

    async def discover_btc_updown_markets(self) -> list[MarketInfo]:
        """Fetch active, not-yet-closed markets matching the search terms,
        keeping only short-duration ones that expire in the future."""
        now = time.time()
        found: dict[str, MarketInfo] = {}
        async with aiohttp.ClientSession() as session:
            params = {"active": "true", "closed": "false", "limit": "500"}
            async with session.get(
                f"{self.base_url}/markets", params=params,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as resp:
                resp.raise_for_status()
                markets = await resp.json()
        for raw in markets:
            text = f"{raw.get('question', '')} {raw.get('slug', '')}".lower()
            if not any(term in text for term in self.search_terms):
                continue
            info = parse_gamma_market(raw)
            if info is None:
                continue
            if info.expiry_ts <= now:
                continue
            if info.expiry_ts - now > 24 * 3600:
                continue  # research targets short-duration markets only
            found[info.market_id] = info
        log.info("discovered %d active BTC up/down markets", len(found))
        return list(found.values())


class PolymarketBookFeed(ReconnectingFeed):
    """Streams order-book snapshots and deltas for a set of outcome tokens."""

    def __init__(
        self,
        ws_url: str,
        on_book: BookCallback,
    ) -> None:
        super().__init__(name="polymarket", url=ws_url)
        self.on_book = on_book
        self._asset_ids: list[str] = []
        self._token_to_market: dict[str, str] = {}
        self._books: dict[str, dict[str, dict[float, float]]] = {}

    def set_markets(self, markets: list[MarketInfo]) -> None:
        """Update the subscription set; takes effect on next (re)connect."""
        self._token_to_market = {}
        for m in markets:
            self._token_to_market[m.yes_token_id] = m.market_id
            self._token_to_market[m.no_token_id] = m.market_id
        self._asset_ids = list(self._token_to_market)

    async def _session(self, ws) -> None:
        if not self._asset_ids:
            raise RuntimeError("no assets to subscribe; retry after discovery")
        await ws.send(json.dumps({"type": "market", "assets_ids": self._asset_ids}))
        async for raw in ws:
            ts_local = time.time()
            payload = json.loads(raw)
            events = payload if isinstance(payload, list) else [payload]
            for event in events:
                await self._handle_event(event, ts_local)

    async def _handle_event(self, event: dict, ts_local: float) -> None:
        etype = event.get("event_type")
        token = event.get("asset_id")
        if not token or token not in self._token_to_market:
            return
        if etype == "book":
            self._books[token] = {
                "bids": {float(l["price"]): float(l["size"]) for l in event.get("bids", [])},
                "asks": {float(l["price"]): float(l["size"]) for l in event.get("asks", [])},
            }
        elif etype == "price_change":
            book = self._books.setdefault(token, {"bids": {}, "asks": {}})
            for change in event.get("changes", []):
                side = "bids" if change.get("side") == "BUY" else "asks"
                price = float(change["price"])
                size = float(change["size"])
                if size <= 0:
                    book[side].pop(price, None)
                else:
                    book[side][price] = size
        else:
            return
        await self.on_book(self._snapshot(token, ts_local))

    def _snapshot(self, token: str, ts_local: float) -> BookSnapshot:
        book = self._books.get(token, {"bids": {}, "asks": {}})
        bids = tuple(
            BookLevel(p, s)
            for p, s in sorted(book["bids"].items(), key=lambda kv: -kv[0])
        )
        asks = tuple(
            BookLevel(p, s)
            for p, s in sorted(book["asks"].items(), key=lambda kv: kv[0])
        )
        return BookSnapshot(
            ts_local=ts_local,
            market_id=self._token_to_market[token],
            token_id=token,
            bids=bids,
            asks=asks,
        )
