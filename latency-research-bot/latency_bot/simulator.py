"""Fill simulation.

Never assumes execution at the displayed price:

* Orders are evaluated against the book as it stands *after* the simulated
  round-trip latency, not the book that generated the signal.
* Touch liquidity survives only with ``fill_probability_at_touch`` (a
  deterministic PRN seeded per trade so runs are reproducible).
* Fills walk real displayed depth, producing partial fills or misses.
"""

from __future__ import annotations

import hashlib

from .models import BookSnapshot, Signal, SimFill, SimTrade
from .risk import RiskManager


def _deterministic_unit(seed: str) -> float:
    """Reproducible pseudo-random float in [0, 1) derived from the trade id."""
    digest = hashlib.sha256(seed.encode()).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


class FillSimulator:
    def __init__(
        self,
        latency_ms: float,
        fill_probability_at_touch: float,
        fee_bps: float,
        risk: RiskManager,
    ) -> None:
        if latency_ms < 0 or not (0.0 <= fill_probability_at_touch <= 1.0):
            raise ValueError("invalid simulator parameters")
        self.latency_ms = latency_ms
        self.fill_probability_at_touch = fill_probability_at_touch
        self.fee_rate = fee_bps / 10_000.0
        self.risk = risk
        self.open_trades: list[SimTrade] = []
        self.closed_trades: list[SimTrade] = []

    def submit(
        self,
        signal: Signal,
        size: float,
        book_after_latency: BookSnapshot,
    ) -> SimTrade:
        """Simulate sending an order and receiving fills.

        ``book_after_latency`` must be the freshest book available at
        signal_time + latency; the caller owns that bookkeeping.
        """
        trade = SimTrade(signal=signal, requested_size=size, latency_ms=self.latency_ms)

        # Limit price: the ask we saw at signal time. We do not chase.
        limit = signal.ask_price

        # Did the touch survive the latency? Deterministic per trade.
        seed = f"{signal.market_id}:{signal.token_id}:{signal.ts_local}"
        touch_survives = _deterministic_unit(seed) < self.fill_probability_at_touch

        remaining = size
        for i, level in enumerate(book_after_latency.asks):
            if level.price > limit + 1e-12:
                break  # book moved through our limit; stop filling
            if i == 0 and not touch_survives:
                continue  # displayed touch liquidity vanished before arrival
            take = min(remaining, level.size)
            if take <= 0:
                continue
            trade.fills.append(SimFill(price=level.price, size=take))
            remaining -= take
            if remaining <= 1e-12:
                break

        cost = trade.cost
        if trade.filled_size <= 0:
            trade.status = "missed"
        elif not self.risk.reserve_exposure(cost):
            # Exposure cap: the trade is recorded as missed, fills discarded.
            trade.fills.clear()
            trade.status = "missed"
        else:
            trade.status = "filled" if remaining <= 1e-12 else "partial"
            self.open_trades.append(trade)
        return trade

    def settle(self, market_id: str, up_paid_out: bool) -> list[SimTrade]:
        """Resolve all open trades for a market per its resolution outcome.

        ``up_paid_out`` must come from the market's actual resolution rules,
        not from the latest BTC print.
        """
        settled: list[SimTrade] = []
        still_open: list[SimTrade] = []
        for trade in self.open_trades:
            if trade.signal.market_id != market_id:
                still_open.append(trade)
                continue
            token_paid = up_paid_out if trade.signal.side == "buy_yes" else not up_paid_out
            self.risk.release_exposure(trade.cost)
            trade.settle(token_paid, fee_rate=self.fee_rate)
            settled.append(trade)
            self.closed_trades.append(trade)
        self.open_trades = still_open
        return settled
