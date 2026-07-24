"""Shared data types."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PriceTick:
    """A BTC price observation from the reference exchange."""
    ts_local: float          # local receipt time (epoch seconds)
    ts_exchange: float       # exchange event time (epoch seconds)
    price: float
    source: str = "binance"


@dataclass(frozen=True)
class BookLevel:
    price: float
    size: float


@dataclass(frozen=True)
class BookSnapshot:
    """Order book state for one outcome token of a prediction market."""
    ts_local: float
    market_id: str
    token_id: str
    bids: tuple[BookLevel, ...]   # sorted best (highest) first
    asks: tuple[BookLevel, ...]   # sorted best (lowest) first

    @property
    def best_bid(self) -> BookLevel | None:
        return self.bids[0] if self.bids else None

    @property
    def best_ask(self) -> BookLevel | None:
        return self.asks[0] if self.asks else None


@dataclass(frozen=True)
class MarketInfo:
    """A short-duration BTC Up/Down prediction market."""
    market_id: str           # condition id
    question: str
    yes_token_id: str        # "Up" outcome token
    no_token_id: str         # "Down" outcome token
    open_ts: float           # market window open (epoch seconds)
    expiry_ts: float         # resolution time (epoch seconds)
    opening_price: float | None   # BTC reference price the market resolves against
    resolution_rules: str    # verbatim rules text; the rules, not the BTC tape, decide
    fee_bps: float = 0.0


@dataclass(frozen=True)
class Signal:
    """A flagged opportunity. Everything needed to audit the decision later."""
    ts_local: float
    market_id: str
    token_id: str
    side: str                # "buy_yes" | "buy_no"
    btc_price: float
    opening_price: float
    time_left_sec: float
    realized_vol: float      # per sqrt(second)
    fair_prob: float         # model probability the purchased token pays out
    ask_price: float         # displayed best ask at signal time
    ask_size: float
    gross_edge: float        # fair_prob - ask_price
    fees: float
    est_slippage: float
    safety_margin: float
    net_edge: float          # gross - fees - slippage - margin; > 0 to flag


@dataclass(frozen=True)
class SimFill:
    price: float
    size: float


@dataclass
class SimTrade:
    """A hypothetical trade produced by the fill simulator."""
    signal: Signal
    requested_size: float
    fills: list[SimFill] = field(default_factory=list)
    latency_ms: float = 0.0
    status: str = "pending"      # pending | filled | partial | missed
    resolution: float | None = None   # 1.0 token paid out, 0.0 it did not
    pnl: float | None = None

    @property
    def filled_size(self) -> float:
        return sum(f.size for f in self.fills)

    @property
    def avg_price(self) -> float | None:
        filled = self.filled_size
        if filled <= 0:
            return None
        return sum(f.price * f.size for f in self.fills) / filled

    @property
    def cost(self) -> float:
        return sum(f.price * f.size for f in self.fills)

    def settle(self, token_paid_out: bool, fee_rate: float = 0.0) -> None:
        self.resolution = 1.0 if token_paid_out else 0.0
        payout = self.resolution * self.filled_size
        fees = self.cost * fee_rate
        self.pnl = payout - self.cost - fees
