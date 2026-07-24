"""Risk controls for the paper-trading simulation.

Everything here gates *simulated* activity: kill switch, stale-feed
detection, clock-skew halt, and a cap on hypothetical exposure. The same
checks would be mandatory (and stricter) in any live system.
"""

from __future__ import annotations

import time
from pathlib import Path


class RiskManager:
    def __init__(
        self,
        max_open_exposure_usd: float,
        stale_feed_sec: float,
        kill_switch_file: str | Path = "KILL",
        clock_ok: "callable[[], bool] | None" = None,
        now: "callable[[], float]" = time.monotonic,
    ) -> None:
        if max_open_exposure_usd <= 0 or stale_feed_sec <= 0:
            raise ValueError("invalid risk parameters")
        self.max_open_exposure_usd = max_open_exposure_usd
        self.stale_feed_sec = stale_feed_sec
        self.kill_switch_file = Path(kill_switch_file)
        self._clock_ok = clock_ok
        self._now = now
        self._last_msg: dict[str, float] = {}
        self._open_exposure_usd = 0.0
        self._tripped: str | None = None

    # --- feed liveness -------------------------------------------------
    def feed_heartbeat(self, feed_name: str) -> None:
        self._last_msg[feed_name] = self._now()

    def stale_feeds(self) -> list[str]:
        now = self._now()
        return sorted(
            name
            for name, last in self._last_msg.items()
            if now - last > self.stale_feed_sec
        )

    # --- exposure ------------------------------------------------------
    @property
    def open_exposure_usd(self) -> float:
        return self._open_exposure_usd

    def reserve_exposure(self, usd: float) -> bool:
        """Claim simulated exposure; False if it would breach the cap."""
        if usd < 0:
            raise ValueError("exposure must be non-negative")
        if self._open_exposure_usd + usd > self.max_open_exposure_usd:
            return False
        self._open_exposure_usd += usd
        return True

    def release_exposure(self, usd: float) -> None:
        self._open_exposure_usd = max(0.0, self._open_exposure_usd - usd)

    # --- kill switch ---------------------------------------------------
    def trip(self, reason: str) -> None:
        """Latch a permanent halt (until process restart)."""
        self._tripped = reason

    def kill_switch_active(self) -> bool:
        return self._tripped is not None or self.kill_switch_file.exists()

    # --- combined gate -------------------------------------------------
    def allow_new_trade(self, required_feeds: "list[str] | None" = None) -> tuple[bool, str]:
        """(allowed, reason). Reason is 'ok' only when everything passes."""
        if self._tripped is not None:
            return False, f"kill switch tripped: {self._tripped}"
        if self.kill_switch_file.exists():
            return False, f"kill switch file present: {self.kill_switch_file}"
        stale = self.stale_feeds()
        if stale:
            return False, f"stale feeds: {', '.join(stale)}"
        for feed in required_feeds or []:
            if feed not in self._last_msg:
                return False, f"feed never seen: {feed}"
        if self._clock_ok is not None and not self._clock_ok():
            return False, "clock skew out of bounds"
        return True, "ok"
