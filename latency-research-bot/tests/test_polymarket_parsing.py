import json

import pytest

from latency_bot.feeds.polymarket import _extract_opening_price, parse_gamma_market


def gamma_fixture(**overrides):
    raw = {
        "id": "12345",
        "conditionId": "0xabc",
        "question": "Bitcoin Up or Down - July 24, 3PM ET",
        "slug": "bitcoin-up-or-down-july-24-3pm-et",
        "description": (
            "This market will resolve to Up if the Binance 1 minute candle "
            "for BTCUSDT at the close time is greater than or equal to the "
            "open price of $118,432.10."
        ),
        "outcomes": json.dumps(["Up", "Down"]),
        "clobTokenIds": json.dumps(["tok-up", "tok-down"]),
        "startDate": "2026-07-24T18:00:00Z",
        "endDate": "2026-07-24T19:00:00Z",
        "takerBaseFee": 0,
    }
    raw.update(overrides)
    return raw


class TestParseGammaMarket:
    def test_parses_complete_market(self):
        info = parse_gamma_market(gamma_fixture())
        assert info is not None
        assert info.market_id == "0xabc"
        assert info.yes_token_id == "tok-up"
        assert info.no_token_id == "tok-down"
        assert info.opening_price == pytest.approx(118_432.10)
        assert info.expiry_ts > info.open_ts
        assert "resolve to Up" in info.resolution_rules

    def test_yes_no_outcome_labels(self):
        info = parse_gamma_market(
            gamma_fixture(outcomes=json.dumps(["Yes", "No"]))
        )
        assert info is not None
        assert info.yes_token_id == "tok-up"

    def test_reversed_outcome_order(self):
        info = parse_gamma_market(gamma_fixture(
            outcomes=json.dumps(["Down", "Up"]),
            clobTokenIds=json.dumps(["tok-down", "tok-up"]),
        ))
        assert info is not None
        assert info.yes_token_id == "tok-up"
        assert info.no_token_id == "tok-down"

    def test_missing_tokens_rejected(self):
        assert parse_gamma_market(gamma_fixture(clobTokenIds=None)) is None

    def test_missing_end_date_rejected(self):
        assert parse_gamma_market(gamma_fixture(endDate=None)) is None

    def test_unrecognized_outcomes_rejected(self):
        raw = gamma_fixture(outcomes=json.dumps(["Higher", "Lower"]))
        assert parse_gamma_market(raw) is None

    def test_no_price_in_rules_means_none(self):
        info = parse_gamma_market(
            gamma_fixture(description="Resolves per the official close.")
        )
        assert info is not None
        assert info.opening_price is None  # must be observed, never guessed


class TestExtractOpeningPrice:
    def test_with_commas(self):
        assert _extract_opening_price("open of $118,432.10") == pytest.approx(118432.10)

    def test_plain(self):
        assert _extract_opening_price("above $95000") == pytest.approx(95000.0)

    def test_absent(self):
        assert _extract_opening_price("no dollars here") is None
