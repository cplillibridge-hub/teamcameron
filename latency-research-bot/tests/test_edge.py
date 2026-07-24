import pytest

from latency_bot.edge import compute_edge, estimate_slippage
from latency_bot.models import BookLevel, BookSnapshot


def make_book(token="tok", asks=(), bids=()):
    return BookSnapshot(
        ts_local=0.0,
        market_id="m1",
        token_id=token,
        bids=tuple(BookLevel(*b) for b in bids),
        asks=tuple(BookLevel(*a) for a in asks),
    )


class TestEstimateSlippage:
    def test_single_level_fill_has_no_price_impact(self):
        book = make_book(asks=[(0.50, 100)])
        assert estimate_slippage(book, 50, 0.002) == pytest.approx(0.0)

    def test_walking_levels_costs_more(self):
        book = make_book(asks=[(0.50, 10), (0.55, 100)])
        slip = estimate_slippage(book, 50, 0.002)
        # avg price = (10*0.50 + 40*0.55)/50 = 0.54; premium 0.04 + 1 level penalty
        assert slip == pytest.approx(0.04 + 0.002)

    def test_insufficient_depth_is_infinite(self):
        book = make_book(asks=[(0.50, 10)])
        assert estimate_slippage(book, 50, 0.002) == float("inf")

    def test_empty_book_is_infinite(self):
        assert estimate_slippage(make_book(), 10, 0.002) == float("inf")


class TestComputeEdge:
    def test_flags_underpriced_yes(self):
        # Model says 60% but YES asks 50c: gross edge 0.10.
        yes = make_book("y", asks=[(0.50, 100)])
        no = make_book("n", asks=[(0.55, 100)])
        r = compute_edge(0.60, yes, no, 10, fee_bps=0, slippage_per_level=0.002,
                         safety_margin=0.02)
        assert r is not None and r.side == "buy_yes"
        assert r.gross_edge == pytest.approx(0.10)
        assert r.net_edge == pytest.approx(0.10 - 0.02)
        assert r.is_opportunity

    def test_flags_underpriced_no(self):
        yes = make_book("y", asks=[(0.70, 100)])
        no = make_book("n", asks=[(0.25, 100)])  # fair NO = 0.40
        r = compute_edge(0.60, yes, no, 10, fee_bps=0, slippage_per_level=0.002,
                         safety_margin=0.02)
        assert r is not None and r.side == "buy_no"
        assert r.is_opportunity

    def test_fees_kill_marginal_edge(self):
        yes = make_book("y", asks=[(0.58, 100)])
        no = make_book("n", asks=[(0.44, 100)])
        no_fee = compute_edge(0.60, yes, no, 10, fee_bps=0,
                              slippage_per_level=0.0, safety_margin=0.0)
        with_fee = compute_edge(0.60, yes, no, 10, fee_bps=500,
                                slippage_per_level=0.0, safety_margin=0.0)
        assert no_fee.is_opportunity
        assert not with_fee.is_opportunity

    def test_safety_margin_kills_marginal_edge(self):
        yes = make_book("y", asks=[(0.59, 100)])
        no = make_book("n", asks=[(0.45, 100)])
        r = compute_edge(0.60, yes, no, 10, fee_bps=0, slippage_per_level=0.0,
                         safety_margin=0.02)
        assert r is not None and not r.is_opportunity

    def test_fair_price_is_never_an_opportunity(self):
        yes = make_book("y", asks=[(0.60, 100)])
        no = make_book("n", asks=[(0.40, 100)])
        r = compute_edge(0.60, yes, no, 10, fee_bps=0, slippage_per_level=0.0,
                         safety_margin=0.01)
        assert r is not None and not r.is_opportunity

    def test_empty_books_return_none(self):
        assert compute_edge(0.6, make_book("y"), make_book("n"), 10,
                            fee_bps=0, slippage_per_level=0.0,
                            safety_margin=0.0) is None
