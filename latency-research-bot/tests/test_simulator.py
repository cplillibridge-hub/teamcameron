import pytest

from latency_bot.models import BookLevel, BookSnapshot, Signal
from latency_bot.risk import RiskManager
from latency_bot.simulator import FillSimulator


def make_signal(market="m1", token="y", side="buy_yes", ask=0.50, ts=1000.0):
    return Signal(
        ts_local=ts, market_id=market, token_id=token, side=side,
        btc_price=100_000, opening_price=99_900, time_left_sec=120,
        realized_vol=0.0003, fair_prob=0.60, ask_price=ask, ask_size=100,
        gross_edge=0.10, fees=0.0, est_slippage=0.0, safety_margin=0.02,
        net_edge=0.08,
    )


def make_book(asks, token="y", market="m1"):
    return BookSnapshot(
        ts_local=0.0, market_id=market, token_id=token,
        bids=(), asks=tuple(BookLevel(*a) for a in asks),
    )


def make_sim(fill_prob=1.0, fee_bps=0.0, max_exposure=10_000.0, tmp_path=None):
    risk = RiskManager(
        max_open_exposure_usd=max_exposure,
        stale_feed_sec=10,
        kill_switch_file=(tmp_path / "KILL") if tmp_path else "KILL-nonexistent",
    )
    return FillSimulator(
        latency_ms=250, fill_probability_at_touch=fill_prob,
        fee_bps=fee_bps, risk=risk,
    )


class TestFills:
    def test_full_fill_at_limit(self):
        sim = make_sim()
        trade = sim.submit(make_signal(ask=0.50), 50, make_book([(0.50, 100)]))
        assert trade.status == "filled"
        assert trade.filled_size == 50
        assert trade.avg_price == pytest.approx(0.50)

    def test_partial_fill_when_depth_is_short(self):
        sim = make_sim()
        trade = sim.submit(make_signal(ask=0.50), 50, make_book([(0.50, 20)]))
        assert trade.status == "partial"
        assert trade.filled_size == 20

    def test_never_fills_above_limit(self):
        # Book moved against us during latency: only levels <= limit fill.
        sim = make_sim()
        trade = sim.submit(
            make_signal(ask=0.50), 50, make_book([(0.52, 100), (0.55, 100)])
        )
        assert trade.status == "missed"
        assert trade.filled_size == 0

    def test_touch_can_vanish(self):
        sim = make_sim(fill_prob=0.0)  # displayed touch never survives
        trade = sim.submit(make_signal(ask=0.50), 50, make_book([(0.50, 100)]))
        assert trade.status == "missed"

    def test_touch_vanish_can_still_fill_deeper_within_limit(self):
        sim = make_sim(fill_prob=0.0)
        trade = sim.submit(
            make_signal(ask=0.50), 50,
            make_book([(0.49, 30), (0.50, 100)]),
        )
        # Level 0 (0.49) vanished; 0.50 is still within limit.
        assert trade.status == "filled"
        assert trade.avg_price == pytest.approx(0.50)

    def test_deterministic_across_runs(self):
        t1 = make_sim(fill_prob=0.5).submit(
            make_signal(ts=1234.5), 50, make_book([(0.50, 100)])
        )
        t2 = make_sim(fill_prob=0.5).submit(
            make_signal(ts=1234.5), 50, make_book([(0.50, 100)])
        )
        assert t1.status == t2.status
        assert t1.filled_size == t2.filled_size


class TestExposureCap:
    def test_trade_blocked_when_cap_exceeded(self, tmp_path):
        sim = make_sim(max_exposure=20.0, tmp_path=tmp_path)
        t1 = sim.submit(make_signal(ts=1.0), 30, make_book([(0.50, 100)]))
        assert t1.status == "filled"  # 30 * 0.50 = $15 reserved
        t2 = sim.submit(make_signal(ts=2.0), 30, make_book([(0.50, 100)]))
        assert t2.status == "missed"  # would exceed $20 cap
        assert sim.risk.open_exposure_usd == pytest.approx(15.0)

    def test_settlement_releases_exposure(self, tmp_path):
        sim = make_sim(max_exposure=20.0, tmp_path=tmp_path)
        sim.submit(make_signal(ts=1.0), 30, make_book([(0.50, 100)]))
        sim.settle("m1", up_paid_out=True)
        assert sim.risk.open_exposure_usd == pytest.approx(0.0)


class TestSettlement:
    def test_winning_yes_trade(self):
        sim = make_sim()
        sim.submit(make_signal(side="buy_yes", ask=0.50), 50, make_book([(0.50, 100)]))
        settled = sim.settle("m1", up_paid_out=True)
        assert len(settled) == 1
        # payout 50 - cost 25 = +25
        assert settled[0].pnl == pytest.approx(25.0)

    def test_losing_yes_trade(self):
        sim = make_sim()
        sim.submit(make_signal(side="buy_yes", ask=0.50), 50, make_book([(0.50, 100)]))
        settled = sim.settle("m1", up_paid_out=False)
        assert settled[0].pnl == pytest.approx(-25.0)

    def test_no_side_wins_when_market_goes_down(self):
        sim = make_sim()
        sim.submit(
            make_signal(side="buy_no", token="n", ask=0.40), 50,
            make_book([(0.40, 100)], token="n"),
        )
        settled = sim.settle("m1", up_paid_out=False)
        assert settled[0].pnl == pytest.approx(50 - 20.0)

    def test_fees_reduce_pnl(self):
        sim = make_sim(fee_bps=100)  # 1% of notional
        sim.submit(make_signal(ask=0.50), 50, make_book([(0.50, 100)]))
        settled = sim.settle("m1", up_paid_out=True)
        assert settled[0].pnl == pytest.approx(25.0 - 0.25)

    def test_only_matching_market_settles(self):
        sim = make_sim()
        sim.submit(make_signal(market="m1", ts=1.0), 10, make_book([(0.50, 100)]))
        sim.submit(
            make_signal(market="m2", ts=2.0), 10,
            make_book([(0.50, 100)], market="m2"),
        )
        settled = sim.settle("m1", up_paid_out=True)
        assert len(settled) == 1
        assert len(sim.open_trades) == 1
        assert sim.open_trades[0].signal.market_id == "m2"
