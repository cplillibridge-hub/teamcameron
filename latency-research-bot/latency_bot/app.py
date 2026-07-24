"""Orchestrator: wires feeds, model, edge detection, simulation, and storage.

Run:  python -m latency_bot.app --data-dir data
      python -m latency_bot.app --report          (offline, prints stats)

There is no --live flag. Live execution exists only as a permanently
disabled interface (latency_bot.execution) and is never wired to feeds.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time

from .clock import ClockSkewMonitor
from .config import Config
from .edge import compute_edge
from .fair_value import RealizedVolEstimator, fair_up_probability
from .feeds.binance import BinanceTradeFeed
from .feeds.polymarket import GammaClient, PolymarketBookFeed
from .models import BookSnapshot, MarketInfo, PriceTick, Signal
from .report import build_report
from .risk import RiskManager
from .simulator import FillSimulator
from .storage import Recorder

log = logging.getLogger("latency_bot")


class ResearchApp:
    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        self.recorder = Recorder(cfg.data_dir)
        self.clock = ClockSkewMonitor(max_skew_ms=cfg.max_clock_skew_ms)
        self.risk = RiskManager(
            max_open_exposure_usd=cfg.max_open_exposure_usd,
            stale_feed_sec=cfg.stale_feed_sec,
            kill_switch_file=cfg.kill_switch_file,
            clock_ok=self.clock.is_acceptable,
        )
        self.vol = RealizedVolEstimator(
            window_sec=cfg.vol_window_sec,
            halflife_sec=cfg.vol_ewma_halflife_sec,
            min_samples=cfg.min_vol_samples,
        )
        self.simulator = FillSimulator(
            latency_ms=cfg.simulated_latency_ms,
            fill_probability_at_touch=cfg.fill_probability_at_touch,
            fee_bps=cfg.taker_fee_bps,
            risk=self.risk,
        )
        self.markets: dict[str, MarketInfo] = {}
        self.latest_books: dict[str, BookSnapshot] = {}  # token_id -> book
        self.latest_btc: PriceTick | None = None
        self._pending: list[asyncio.Task] = []

        self.gamma = GammaClient(cfg.polymarket_gamma_url, cfg.market_search_terms)
        self.binance = BinanceTradeFeed(
            cfg.binance_ws_url, cfg.binance_symbol, self.on_btc_tick
        )
        self.poly = PolymarketBookFeed(cfg.polymarket_ws_url, self.on_book)

    # --- feed callbacks -------------------------------------------------
    async def on_btc_tick(self, tick: PriceTick) -> None:
        self.latest_btc = tick
        self.risk.feed_heartbeat("binance")
        self.clock.observe(tick.ts_exchange, tick.ts_local)
        self.vol.add_tick(tick.ts_exchange, tick.price)
        self.recorder.record_tick(tick)

    async def on_book(self, book: BookSnapshot) -> None:
        self.latest_books[book.token_id] = book
        self.risk.feed_heartbeat("polymarket")
        self.recorder.record_book(book)
        await self.evaluate(book.market_id)

    # --- signal path ----------------------------------------------------
    async def evaluate(self, market_id: str) -> None:
        market = self.markets.get(market_id)
        tick = self.latest_btc
        if market is None or tick is None:
            return
        if market.opening_price is None:
            return  # never guess the strike; wait for the rules to state it
        now = time.time()
        time_left = market.expiry_ts - now
        if time_left <= 0:
            return
        vol = self.vol.vol_per_sqrt_sec()
        if vol is None:
            return  # not enough return history yet
        allowed, reason = self.risk.allow_new_trade(
            required_feeds=["binance", "polymarket"]
        )
        if not allowed:
            log.debug("signal suppressed: %s", reason)
            return
        yes_book = self.latest_books.get(market.yes_token_id)
        no_book = self.latest_books.get(market.no_token_id)
        if yes_book is None or no_book is None:
            return
        if now - tick.ts_local > self.cfg.stale_feed_sec:
            return  # BTC price too old to compare against a live book

        fair_up = fair_up_probability(
            tick.price, market.opening_price, time_left, vol
        )
        result = compute_edge(
            fair_up=fair_up,
            yes_book=yes_book,
            no_book=no_book,
            size=self.cfg.min_order_size,
            fee_bps=market.fee_bps or self.cfg.taker_fee_bps,
            slippage_per_level=self.cfg.slippage_per_level,
            safety_margin=self.cfg.safety_margin,
        )
        if result is None or not result.is_opportunity:
            return

        token_id = (
            market.yes_token_id if result.side == "buy_yes" else market.no_token_id
        )
        signal = Signal(
            ts_local=now,
            market_id=market_id,
            token_id=token_id,
            side=result.side,
            btc_price=tick.price,
            opening_price=market.opening_price,
            time_left_sec=time_left,
            realized_vol=vol,
            fair_prob=result.fair_prob,
            ask_price=result.ask_price,
            ask_size=result.ask_size,
            gross_edge=result.gross_edge,
            fees=result.fees,
            est_slippage=result.est_slippage,
            safety_margin=result.safety_margin,
            net_edge=result.net_edge,
        )
        self.recorder.record_signal(signal)
        log.info(
            "SIGNAL %s %s fair=%.3f ask=%.3f net_edge=%.4f",
            result.side, market.question[:60], result.fair_prob,
            result.ask_price, result.net_edge,
        )
        task = asyncio.create_task(self._simulate_after_latency(signal))
        self._pending.append(task)
        task.add_done_callback(self._pending.remove)

    async def _simulate_after_latency(self, signal: Signal) -> None:
        """Wait out the simulated round trip, then fill against the book as
        it stands *then* — never the book that produced the signal."""
        await asyncio.sleep(self.cfg.simulated_latency_ms / 1000.0)
        book = self.latest_books.get(signal.token_id)
        if book is None:
            return
        size = min(self.cfg.max_order_size, max(self.cfg.min_order_size, signal.ask_size))
        trade = self.simulator.submit(signal, size, book)
        self.recorder.record_trade(trade)

    # --- market lifecycle -----------------------------------------------
    async def refresh_markets_loop(self) -> None:
        while True:
            try:
                discovered = await self.gamma.discover_btc_updown_markets()
                for m in discovered:
                    if m.market_id not in self.markets:
                        self.markets[m.market_id] = m
                        self.recorder.record_market(m)
                self.poly.set_markets(list(self.markets.values()))
                await self._settle_expired()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.warning("market refresh failed: %s", exc)
            await asyncio.sleep(self.cfg.market_refresh_sec)

    async def _settle_expired(self) -> None:
        """Settle simulated trades for expired markets.

        Research approximation: outcome inferred from the last observed BTC
        price vs the opening price. The market's actual resolution source can
        differ — the verbatim rules are recorded per market so results can be
        re-checked against official resolutions before trusting the PnL.
        """
        now = time.time()
        for market_id, market in list(self.markets.items()):
            if market.expiry_ts > now:
                continue
            tick = self.latest_btc
            if tick is not None and market.opening_price is not None:
                up_paid = tick.price >= market.opening_price
                for trade in self.simulator.settle(market_id, up_paid):
                    self.recorder.record_trade(trade)
            del self.markets[market_id]

    # --- lifecycle -------------------------------------------------------
    async def run(self) -> None:
        log.info("starting paper-trading research app (NO live orders)")
        tasks = [
            asyncio.create_task(self.binance.run(), name="binance"),
            asyncio.create_task(self.poly.run(), name="polymarket"),
            asyncio.create_task(self.refresh_markets_loop(), name="discovery"),
            asyncio.create_task(self._watchdog(), name="watchdog"),
        ]
        try:
            await asyncio.gather(*tasks)
        finally:
            for t in tasks:
                t.cancel()

    async def _watchdog(self) -> None:
        while True:
            await asyncio.sleep(2.0)
            if self.risk.kill_switch_active():
                log.error("kill switch active - shutting down")
                self.binance.stop()
                self.poly.stop()
                for task in asyncio.all_tasks():
                    if task is not asyncio.current_task():
                        task.cancel()
                return
            stale = self.risk.stale_feeds()
            if stale:
                log.warning("stale feeds (signals suppressed): %s", stale)
            if not self.clock.is_acceptable():
                log.warning(
                    "clock skew %.0fms exceeds bound (signals suppressed)",
                    self.clock.skew_ms() or 0.0,
                )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Paper-trading research bot (never places real orders)"
    )
    parser.add_argument("--config", help="path to JSON config file")
    parser.add_argument("--data-dir", help="override data directory")
    parser.add_argument(
        "--report", action="store_true",
        help="print a performance report from recorded data and exit",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    cfg = Config.load(args.config)
    if args.data_dir:
        cfg = Config(**{**cfg.__dict__, "data_dir": args.data_dir})

    if args.report:
        print(build_report(cfg.data_dir))
        return 0

    app = ResearchApp(cfg)
    try:
        asyncio.run(app.run())
    except KeyboardInterrupt:
        log.info("interrupted; shutting down")
    return 0


if __name__ == "__main__":
    sys.exit(main())
