"""Fair probability model for BTC Up/Down markets.

Models log price as driftless Brownian motion over the short remaining
window, with volatility estimated from recent realized returns (EWMA).
The "Up" token's fair value is then the digital-option probability
P(S_T >= K) = Phi(d2) with d2 = ln(S/K)/(sigma*sqrt(tau)) - sigma*sqrt(tau)/2.
"""

from __future__ import annotations

import math
from collections import deque


def _phi(x: float) -> float:
    """Standard normal CDF."""
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def fair_up_probability(
    spot: float,
    strike: float,
    time_left_sec: float,
    vol_per_sqrt_sec: float,
) -> float:
    """Probability that BTC finishes at or above ``strike`` at expiry."""
    if spot <= 0 or strike <= 0:
        raise ValueError("spot and strike must be positive")
    if time_left_sec <= 0 or vol_per_sqrt_sec <= 0:
        # Window closed (or no uncertainty): outcome is decided by position.
        return 1.0 if spot >= strike else 0.0
    sigma_t = vol_per_sqrt_sec * math.sqrt(time_left_sec)
    d2 = math.log(spot / strike) / sigma_t - 0.5 * sigma_t
    return _phi(d2)


class RealizedVolEstimator:
    """EWMA realized volatility from a stream of (timestamp, price) ticks.

    Returns volatility in per-sqrt-second units so it composes directly
    with a time-to-expiry measured in seconds.
    """

    def __init__(
        self,
        window_sec: float = 600.0,
        halflife_sec: float = 120.0,
        min_samples: int = 30,
    ) -> None:
        if window_sec <= 0 or halflife_sec <= 0 or min_samples < 2:
            raise ValueError("invalid estimator parameters")
        self.window_sec = window_sec
        self.halflife_sec = halflife_sec
        self.min_samples = min_samples
        self._ticks: deque[tuple[float, float]] = deque()

    def add_tick(self, ts: float, price: float) -> None:
        if price <= 0:
            return
        if self._ticks and ts <= self._ticks[-1][0]:
            return  # ignore out-of-order or duplicate timestamps
        self._ticks.append((ts, price))
        cutoff = ts - self.window_sec
        while self._ticks and self._ticks[0][0] < cutoff:
            self._ticks.popleft()

    @property
    def sample_count(self) -> int:
        return len(self._ticks)

    def vol_per_sqrt_sec(self) -> float | None:
        """EWMA volatility, or None until enough samples exist."""
        if len(self._ticks) < self.min_samples:
            return None
        ticks = list(self._ticks)
        newest = ticks[-1][0]
        decay = math.log(2.0) / self.halflife_sec
        num = 0.0
        den = 0.0
        for (t0, p0), (t1, p1) in zip(ticks, ticks[1:]):
            dt = t1 - t0
            if dt <= 0:
                continue
            r = math.log(p1 / p0)
            w = math.exp(-decay * (newest - t1))
            num += w * (r * r) / dt   # variance rate per second
            den += w
        if den <= 0:
            return None
        return math.sqrt(num / den)
