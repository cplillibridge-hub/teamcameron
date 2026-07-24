"""Edge computation: flag an opportunity only when the estimated advantage
survives the actual market fee, spread, simulated slippage, and a safety
margin."""

from __future__ import annotations

from dataclasses import dataclass

from .models import BookSnapshot


@dataclass(frozen=True)
class EdgeResult:
    side: str            # "buy_yes" | "buy_no"
    fair_prob: float     # probability the purchased token pays out
    ask_price: float
    ask_size: float
    gross_edge: float
    fees: float
    est_slippage: float
    safety_margin: float
    net_edge: float

    @property
    def is_opportunity(self) -> bool:
        return self.net_edge > 0.0


def estimate_slippage(
    book: BookSnapshot, size: float, slippage_per_level: float
) -> float:
    """Cost above the touch to fill ``size``, plus a per-level penalty.

    Returns the expected average premium over the best ask, in probability
    points. If the displayed book cannot fill the size at all, returns
    float('inf') so no opportunity is flagged on phantom liquidity.
    """
    if size <= 0:
        raise ValueError("size must be positive")
    if not book.asks:
        return float("inf")
    remaining = size
    cost = 0.0
    levels_used = 0
    for level in book.asks:
        take = min(remaining, level.size)
        cost += take * level.price
        remaining -= take
        levels_used += 1
        if remaining <= 1e-12:
            break
    if remaining > 1e-12:
        return float("inf")
    avg_price = cost / size
    best = book.asks[0].price
    return (avg_price - best) + slippage_per_level * (levels_used - 1)


def compute_edge(
    fair_up: float,
    yes_book: BookSnapshot,
    no_book: BookSnapshot,
    size: float,
    fee_bps: float,
    slippage_per_level: float,
    safety_margin: float,
) -> EdgeResult | None:
    """Evaluate both sides and return the better one, or None if no book.

    ``fair_up`` is the model probability of the Up outcome; the Down token's
    fair value is 1 - fair_up.
    """
    candidates: list[EdgeResult] = []
    for side, fair, book in (
        ("buy_yes", fair_up, yes_book),
        ("buy_no", 1.0 - fair_up, no_book),
    ):
        best_ask = book.best_ask
        if best_ask is None or best_ask.size <= 0:
            continue
        slip = estimate_slippage(book, min(size, sum(l.size for l in book.asks)), slippage_per_level)
        if slip == float("inf"):
            continue
        # Fee charged on notional at the fill price, expressed in prob points.
        fees = best_ask.price * fee_bps / 10_000.0
        gross = fair - best_ask.price
        net = gross - fees - slip - safety_margin
        candidates.append(
            EdgeResult(
                side=side,
                fair_prob=fair,
                ask_price=best_ask.price,
                ask_size=best_ask.size,
                gross_edge=gross,
                fees=fees,
                est_slippage=slip,
                safety_margin=safety_margin,
                net_edge=net,
            )
        )
    if not candidates:
        return None
    return max(candidates, key=lambda c: c.net_edge)
