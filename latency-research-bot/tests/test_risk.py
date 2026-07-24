from latency_bot.clock import ClockSkewMonitor
from latency_bot.risk import RiskManager


def make_risk(tmp_path, now=None, **kw):
    defaults = dict(
        max_open_exposure_usd=100.0,
        stale_feed_sec=5.0,
        kill_switch_file=tmp_path / "KILL",
    )
    defaults.update(kw)
    if now is not None:
        defaults["now"] = now
    return RiskManager(**defaults)


class TestKillSwitch:
    def test_file_halts_trading(self, tmp_path):
        risk = make_risk(tmp_path)
        risk.feed_heartbeat("binance")
        allowed, _ = risk.allow_new_trade()
        assert allowed
        (tmp_path / "KILL").touch()
        allowed, reason = risk.allow_new_trade()
        assert not allowed and "kill switch" in reason

    def test_tripped_latch_persists(self, tmp_path):
        risk = make_risk(tmp_path)
        risk.trip("manual test")
        allowed, reason = risk.allow_new_trade()
        assert not allowed and "manual test" in reason


class TestStaleFeeds:
    def test_quiet_feed_blocks_trading(self, tmp_path):
        clock = {"t": 0.0}
        risk = make_risk(tmp_path, now=lambda: clock["t"])
        risk.feed_heartbeat("binance")
        risk.feed_heartbeat("polymarket")
        clock["t"] = 3.0
        assert risk.allow_new_trade()[0]
        clock["t"] = 10.0  # binance & polymarket last seen at t=0
        allowed, reason = risk.allow_new_trade()
        assert not allowed and "stale" in reason

    def test_heartbeat_recovers(self, tmp_path):
        clock = {"t": 0.0}
        risk = make_risk(tmp_path, now=lambda: clock["t"])
        risk.feed_heartbeat("binance")
        clock["t"] = 10.0
        assert not risk.allow_new_trade()[0]
        risk.feed_heartbeat("binance")
        assert risk.allow_new_trade()[0]

    def test_required_feed_never_seen(self, tmp_path):
        risk = make_risk(tmp_path)
        allowed, reason = risk.allow_new_trade(required_feeds=["binance"])
        assert not allowed and "never seen" in reason


class TestExposure:
    def test_reserve_and_release(self, tmp_path):
        risk = make_risk(tmp_path)
        assert risk.reserve_exposure(60.0)
        assert not risk.reserve_exposure(50.0)  # 110 > 100 cap
        risk.release_exposure(60.0)
        assert risk.reserve_exposure(50.0)

    def test_release_never_goes_negative(self, tmp_path):
        risk = make_risk(tmp_path)
        risk.release_exposure(999.0)
        assert risk.open_exposure_usd == 0.0


class TestClockGate:
    def test_bad_clock_blocks_trading(self, tmp_path):
        risk = make_risk(tmp_path, clock_ok=lambda: False)
        risk.feed_heartbeat("binance")
        allowed, reason = risk.allow_new_trade()
        assert not allowed and "clock" in reason


class TestClockSkewMonitor:
    def test_small_offset_ok(self):
        mon = ClockSkewMonitor(max_skew_ms=1500)
        for i in range(20):
            mon.observe(ts_exchange=100.0 + i, ts_local=100.05 + i)  # 50ms transit
        assert mon.is_acceptable()
        assert abs(mon.skew_ms() - 50.0) < 1.0

    def test_large_offset_flagged(self):
        mon = ClockSkewMonitor(max_skew_ms=1500)
        for i in range(20):
            mon.observe(ts_exchange=100.0 + i, ts_local=103.0 + i)  # 3s off
        assert not mon.is_acceptable()

    def test_insufficient_samples_defaults_to_ok(self):
        mon = ClockSkewMonitor()
        mon.observe(100.0, 200.0)
        assert mon.skew_ms() is None
        assert mon.is_acceptable()

    def test_outlier_resistant(self):
        mon = ClockSkewMonitor(max_skew_ms=1500)
        for i in range(50):
            mon.observe(100.0 + i, 100.05 + i)
        mon.observe(200.0, 250.0)  # one 50s outlier must not trip it
        assert mon.is_acceptable()
