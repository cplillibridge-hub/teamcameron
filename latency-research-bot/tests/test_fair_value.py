import math

import pytest

from latency_bot.fair_value import RealizedVolEstimator, fair_up_probability


class TestFairUpProbability:
    def test_at_the_money_is_half(self):
        p = fair_up_probability(100_000, 100_000, 300, 0.0002)
        assert p == pytest.approx(0.5, abs=0.01)

    def test_deep_in_the_money(self):
        assert fair_up_probability(101_000, 100_000, 60, 0.0002) > 0.95

    def test_deep_out_of_the_money(self):
        assert fair_up_probability(99_000, 100_000, 60, 0.0002) < 0.05

    def test_monotonic_in_spot(self):
        probs = [
            fair_up_probability(s, 100_000, 300, 0.0003)
            for s in (99_500, 99_900, 100_000, 100_100, 100_500)
        ]
        assert probs == sorted(probs)

    def test_bounded(self):
        for spot in (50_000, 100_000, 200_000):
            p = fair_up_probability(spot, 100_000, 3600, 0.001)
            assert 0.0 <= p <= 1.0

    def test_expired_window_is_indicator(self):
        assert fair_up_probability(100_001, 100_000, 0, 0.0002) == 1.0
        assert fair_up_probability(99_999, 100_000, 0, 0.0002) == 0.0

    def test_more_time_pulls_toward_half(self):
        near = fair_up_probability(100_200, 100_000, 30, 0.0003)
        far = fair_up_probability(100_200, 100_000, 3600, 0.0003)
        assert abs(far - 0.5) < abs(near - 0.5)

    def test_rejects_bad_inputs(self):
        with pytest.raises(ValueError):
            fair_up_probability(-1, 100_000, 60, 0.0002)
        with pytest.raises(ValueError):
            fair_up_probability(100_000, 0, 60, 0.0002)


class TestRealizedVolEstimator:
    def test_needs_min_samples(self):
        est = RealizedVolEstimator(min_samples=10)
        for i in range(9):
            est.add_tick(float(i), 100_000 + i)
        assert est.vol_per_sqrt_sec() is None
        est.add_tick(9.0, 100_009)
        assert est.vol_per_sqrt_sec() is not None

    def test_recovers_constant_vol(self):
        # Deterministic alternating returns of magnitude r per 1s step:
        # realized vol should be ~r per sqrt-second.
        r = 0.0004
        est = RealizedVolEstimator(window_sec=1000, halflife_sec=500, min_samples=10)
        price = 100_000.0
        for i in range(200):
            price *= math.exp(r if i % 2 == 0 else -r)
            est.add_tick(float(i), price)
        vol = est.vol_per_sqrt_sec()
        assert vol == pytest.approx(r, rel=0.05)

    def test_flat_prices_give_zero_vol(self):
        est = RealizedVolEstimator(min_samples=5)
        for i in range(50):
            est.add_tick(float(i), 100_000.0)
        assert est.vol_per_sqrt_sec() == pytest.approx(0.0, abs=1e-12)

    def test_window_eviction(self):
        est = RealizedVolEstimator(window_sec=10, min_samples=2)
        for i in range(100):
            est.add_tick(float(i), 100_000 + i)
        assert est.sample_count <= 11

    def test_ignores_out_of_order_ticks(self):
        est = RealizedVolEstimator(min_samples=2)
        est.add_tick(10.0, 100_000)
        est.add_tick(5.0, 90_000)  # stale, must be dropped
        assert est.sample_count == 1
