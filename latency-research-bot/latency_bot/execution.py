"""Live execution interface — permanently disabled by design.

The architecture requires that live order placement exist only as an
interface that cannot be enabled accidentally:

* There is no configuration flag, environment variable, or constructor
  argument that turns it on.
* ``DisabledLiveExecution`` raises before validating anything, so no code
  path can partially execute an order.
* The class refuses subclassing, so nothing can override ``place_order``
  with a working implementation while still passing ``isinstance`` checks
  used elsewhere in the app.

Going live would require deliberately writing a new module, a new class,
and new wiring in app.py — a human decision, never a runtime one.
"""

from __future__ import annotations

from abc import ABC, abstractmethod


class LiveTradingDisabledError(RuntimeError):
    """Raised on any attempt to place a real order."""


class ExecutionInterface(ABC):
    """What a live executor would look like. Only the disabled stub exists."""

    @abstractmethod
    def place_order(
        self, market_id: str, token_id: str, side: str, price: float, size: float
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def cancel_all(self) -> None:
        raise NotImplementedError


class DisabledLiveExecution(ExecutionInterface):
    """The only live executor in this codebase. Every call raises."""

    ENABLED = False  # informational constant; nothing reads it to decide

    def __init_subclass__(cls, **kwargs) -> None:
        raise TypeError(
            "DisabledLiveExecution must not be subclassed; live trading is "
            "out of scope for this research system"
        )

    def place_order(self, market_id, token_id, side, price, size) -> None:
        raise LiveTradingDisabledError(
            "Live trading is disabled in this research build. No real order "
            "was, or can be, placed."
        )

    def cancel_all(self) -> None:
        raise LiveTradingDisabledError(
            "Live trading is disabled in this research build."
        )
