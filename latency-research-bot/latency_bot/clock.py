"""Clock-skew monitoring.

Compares exchange event timestamps with local receipt times. A persistent
offset means either the local clock is wrong or network latency is large;
both invalidate latency-sensitive signals, so the risk manager halts on it.
"""

from __future__ import annotations

import statistics
from collections import deque


class ClockSkewMonitor:
    def __init__(self, max_skew_ms: float = 1500.0, window: int = 200) -> None:
        if max_skew_ms <= 0 or window < 5:
            raise ValueError("invalid clock monitor parameters")
        self.max_skew_ms = max_skew_ms
        self._diffs_ms: deque[float] = deque(maxlen=window)

    def observe(self, ts_exchange: float, ts_local: float) -> None:
        """Record one (exchange event time, local receipt time) pair, seconds."""
        self._diffs_ms.append((ts_local - ts_exchange) * 1000.0)

    def skew_ms(self) -> float | None:
        """Median local-minus-exchange offset in ms, or None if too few samples.

        A positive value includes genuine network transit time, so a small
        positive median is normal; the threshold should allow for that.
        """
        if len(self._diffs_ms) < 5:
            return None
        return statistics.median(self._diffs_ms)

    def is_acceptable(self) -> bool:
        """False once the measured offset exceeds the configured bound."""
        skew = self.skew_ms()
        if skew is None:
            return True  # not enough data to condemn the clock yet
        return abs(skew) <= self.max_skew_ms
