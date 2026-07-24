import pytest

from latency_bot.models import (
    BookLevel,
    BookSnapshot,
    MarketInfo,
    PriceTick,
    Signal,
    SimFill,
    SimTrade,
)
from latency_bot.report import build_report
from latency_bot.storage import CsvAppender, Recorder


def make_signal(**kw):
    defaults = dict(
        ts_local=1000.0, market_id="m1", token_id="y", side="buy_yes",
        btc_price=100_000.0, opening_price=99_900.0, time_left_sec=120.0,
        realized_vol=0.0003, fair_prob=0.60, ask_price=0.50, ask_size=100.0,
        gross_edge=0.10, fees=0.0, est_slippage=0.0, safety_margin=0.02,
        net_edge=0.08,
    )
    defaults.update(kw)
    return Signal(**defaults)


class TestCsvAppender:
    def test_roundtrip(self, tmp_path):
        w = CsvAppender(tmp_path / "x.csv", ["a", "b"])
        w.append({"a": 1, "b": "two"})
        w.append({"a": 3, "b": "four"})
        rows = w.read_all()
        assert rows == [{"a": "1", "b": "two"}, {"a": "3", "b": "four"}]

    def test_header_written_once(self, tmp_path):
        path = tmp_path / "x.csv"
        CsvAppender(path, ["a"]).append({"a": 1})
        CsvAppender(path, ["a"]).append({"a": 2})  # reopen must not re-header
        assert path.read_text().count("a\n") == 1
        assert len(CsvAppender(path, ["a"]).read_all()) == 2

    def test_rejects_unknown_columns(self, tmp_path):
        w = CsvAppender(tmp_path / "x.csv", ["a"])
        with pytest.raises(ValueError):
            w.append({"a": 1, "oops": 2})


class TestRecorder:
    def test_records_all_entities(self, tmp_path):
        rec = Recorder(tmp_path)
        rec.record_tick(PriceTick(1.0, 0.9, 100_000.0))
        rec.record_book(BookSnapshot(
            ts_local=1.0, market_id="m1", token_id="y",
            bids=(BookLevel(0.49, 10),), asks=(BookLevel(0.51, 20),),
        ))
        rec.record_market(MarketInfo(
            market_id="m1", question="BTC up?", yes_token_id="y",
            no_token_id="n", open_ts=0.0, expiry_ts=3600.0,
            opening_price=99_900.0, resolution_rules="Resolves per Binance 1m close.",
        ))
        rec.record_signal(make_signal())
        trade = SimTrade(signal=make_signal(), requested_size=50,
                         fills=[SimFill(0.50, 50)], status="filled")
        trade.settle(token_paid_out=True)
        rec.record_trade(trade)

        assert len(rec.ticks.read_all()) == 1
        assert len(rec.books.read_all()) == 1
        assert len(rec.markets.read_all()) == 1
        assert len(rec.signals.read_all()) == 1
        rows = rec.trades.read_all()
        assert len(rows) == 1
        assert float(rows[0]["pnl"]) == pytest.approx(25.0)


class TestReport:
    def test_empty_data_dir(self, tmp_path):
        out = build_report(tmp_path)
        assert "No simulated trades" in out

    def test_report_with_trades(self, tmp_path):
        rec = Recorder(tmp_path)
        rec.record_signal(make_signal())
        win = SimTrade(signal=make_signal(fair_prob=0.7), requested_size=50,
                       fills=[SimFill(0.50, 50)], status="filled")
        win.settle(token_paid_out=True)
        loss = SimTrade(signal=make_signal(ts_local=2000.0, fair_prob=0.6),
                        requested_size=50, fills=[SimFill(0.50, 50)],
                        status="filled")
        loss.settle(token_paid_out=False)
        miss = SimTrade(signal=make_signal(ts_local=3000.0), requested_size=50,
                        status="missed")
        for t in (win, loss, miss):
            rec.record_trade(t)

        out = build_report(tmp_path)
        assert "trades attempted:       3" in out
        assert "fill rate:              66.7%" in out
        assert "win rate:               50.0%" in out
        assert "Brier score" in out
        assert "No real orders were placed" in out
