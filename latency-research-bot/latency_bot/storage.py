"""Append-only CSV recording of everything the system observes and decides."""

from __future__ import annotations

import csv
import dataclasses
import json
from pathlib import Path

from .models import BookSnapshot, MarketInfo, PriceTick, Signal, SimTrade


class CsvAppender:
    """Appends dict rows to a CSV file, writing the header once."""

    def __init__(self, path: str | Path, fieldnames: list[str]) -> None:
        self.path = Path(path)
        self.fieldnames = fieldnames
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists() or self.path.stat().st_size == 0:
            with self.path.open("w", newline="") as f:
                csv.DictWriter(f, fieldnames=fieldnames).writeheader()

    def append(self, row: dict) -> None:
        unknown = set(row) - set(self.fieldnames)
        if unknown:
            raise ValueError(f"unknown columns: {sorted(unknown)}")
        with self.path.open("a", newline="") as f:
            csv.DictWriter(f, fieldnames=self.fieldnames).writerow(row)

    def read_all(self) -> list[dict]:
        with self.path.open(newline="") as f:
            return list(csv.DictReader(f))


class Recorder:
    """One place that owns every output file."""

    def __init__(self, data_dir: str | Path) -> None:
        d = Path(data_dir)
        self.ticks = CsvAppender(
            d / "btc_ticks.csv",
            ["ts_local", "ts_exchange", "price", "source"],
        )
        self.books = CsvAppender(
            d / "books.csv",
            ["ts_local", "market_id", "token_id",
             "best_bid", "best_bid_size", "best_ask", "best_ask_size",
             "bid_depth", "ask_depth"],
        )
        self.markets = CsvAppender(
            d / "markets.csv",
            ["market_id", "question", "yes_token_id", "no_token_id",
             "open_ts", "expiry_ts", "opening_price", "fee_bps",
             "resolution_rules"],
        )
        self.signals = CsvAppender(
            d / "signals.csv",
            [f.name for f in dataclasses.fields(Signal)],
        )
        self.trades = CsvAppender(
            d / "trades.csv",
            ["ts_local", "market_id", "token_id", "side", "status",
             "requested_size", "filled_size", "avg_price", "cost",
             "latency_ms", "fair_prob", "net_edge", "resolution", "pnl",
             "fills_json"],
        )

    def record_tick(self, t: PriceTick) -> None:
        self.ticks.append(dataclasses.asdict(t))

    def record_book(self, b: BookSnapshot) -> None:
        bb, ba = b.best_bid, b.best_ask
        self.books.append({
            "ts_local": b.ts_local,
            "market_id": b.market_id,
            "token_id": b.token_id,
            "best_bid": bb.price if bb else "",
            "best_bid_size": bb.size if bb else "",
            "best_ask": ba.price if ba else "",
            "best_ask_size": ba.size if ba else "",
            "bid_depth": sum(l.size for l in b.bids),
            "ask_depth": sum(l.size for l in b.asks),
        })

    def record_market(self, m: MarketInfo) -> None:
        self.markets.append(dataclasses.asdict(m))

    def record_signal(self, s: Signal) -> None:
        self.signals.append(dataclasses.asdict(s))

    def record_trade(self, t: SimTrade) -> None:
        s = t.signal
        self.trades.append({
            "ts_local": s.ts_local,
            "market_id": s.market_id,
            "token_id": s.token_id,
            "side": s.side,
            "status": t.status,
            "requested_size": t.requested_size,
            "filled_size": t.filled_size,
            "avg_price": t.avg_price if t.avg_price is not None else "",
            "cost": t.cost,
            "latency_ms": t.latency_ms,
            "fair_prob": s.fair_prob,
            "net_edge": s.net_edge,
            "resolution": t.resolution if t.resolution is not None else "",
            "pnl": t.pnl if t.pnl is not None else "",
            "fills_json": json.dumps([dataclasses.asdict(f) for f in t.fills]),
        })
