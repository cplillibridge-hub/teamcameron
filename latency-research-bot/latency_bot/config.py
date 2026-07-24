"""Runtime configuration for the paper-trading research system."""

from __future__ import annotations

import json
from dataclasses import dataclass, field, fields
from pathlib import Path


@dataclass(frozen=True)
class Config:
    # --- data feeds ---
    binance_ws_url: str = "wss://stream.binance.com:9443/ws"
    binance_symbol: str = "btcusdt"
    polymarket_gamma_url: str = "https://gamma-api.polymarket.com"
    polymarket_ws_url: str = "wss://ws-subscriptions-clob.polymarket.com/ws/market"
    market_search_terms: tuple[str, ...] = ("bitcoin up or down", "btc up or down")
    market_refresh_sec: float = 60.0

    # --- fair value model ---
    vol_window_sec: float = 600.0        # lookback for realized volatility
    vol_ewma_halflife_sec: float = 120.0
    min_vol_samples: int = 30

    # --- signal thresholds (all costs are subtracted before flagging) ---
    taker_fee_bps: float = 0.0           # set to the actual market fee in bps
    safety_margin: float = 0.02          # probability points of required cushion
    slippage_per_level: float = 0.002    # extra cost per depth level consumed
    min_order_size: float = 5.0          # shares
    max_order_size: float = 100.0        # shares

    # --- execution simulation ---
    simulated_latency_ms: float = 250.0  # signal -> exchange, round trip
    fill_probability_at_touch: float = 0.6  # chance the touch liquidity is still there

    # --- risk / safety ---
    max_open_exposure_usd: float = 500.0  # cap on *simulated* exposure
    stale_feed_sec: float = 10.0          # halt signals if a feed goes quiet
    max_clock_skew_ms: float = 1500.0     # halt signals if local clock drifts
    kill_switch_file: str = "KILL"        # touch this file to halt everything

    # --- storage ---
    data_dir: str = "data"

    @staticmethod
    def load(path: str | Path | None = None) -> "Config":
        """Load config from a JSON file, falling back to defaults."""
        if path is None:
            return Config()
        raw = json.loads(Path(path).read_text())
        known = {f.name for f in fields(Config)}
        unknown = set(raw) - known
        if unknown:
            raise ValueError(f"Unknown config keys: {sorted(unknown)}")
        if isinstance(raw.get("market_search_terms"), list):
            raw["market_search_terms"] = tuple(raw["market_search_terms"])
        return Config(**raw)
