"""Live execution must be impossible to trigger, by any path."""

import pytest

from latency_bot.execution import (
    DisabledLiveExecution,
    ExecutionInterface,
    LiveTradingDisabledError,
)


class TestDisabledLiveExecution:
    def test_place_order_always_raises(self):
        ex = DisabledLiveExecution()
        with pytest.raises(LiveTradingDisabledError):
            ex.place_order("m1", "tok", "buy", 0.5, 10)

    def test_cancel_all_always_raises(self):
        with pytest.raises(LiveTradingDisabledError):
            DisabledLiveExecution().cancel_all()

    def test_no_enable_knob_exists(self):
        ex = DisabledLiveExecution()
        assert DisabledLiveExecution.ENABLED is False
        # Even flipping the informational constant changes nothing:
        # place_order raises unconditionally, reading no state.
        try:
            DisabledLiveExecution.ENABLED = True
            with pytest.raises(LiveTradingDisabledError):
                ex.place_order("m1", "tok", "buy", 0.5, 10)
        finally:
            DisabledLiveExecution.ENABLED = False

    def test_cannot_subclass_into_a_live_executor(self):
        with pytest.raises(TypeError):
            class SneakyLive(DisabledLiveExecution):
                def place_order(self, *a, **k):
                    return "sent"

    def test_is_the_only_concrete_executor(self):
        concrete = [
            cls for cls in ExecutionInterface.__subclasses__()
            if not getattr(cls, "__abstractmethods__", None)
        ]
        assert concrete == [DisabledLiveExecution]

    def test_no_wallet_or_key_handling_anywhere(self):
        # The package must never reference private keys or seed phrases.
        import pathlib

        import latency_bot

        pkg_dir = pathlib.Path(latency_bot.__file__).parent
        forbidden = ("private_key", "PRIVATE_KEY", "seed_phrase", "mnemonic")
        for py in pkg_dir.rglob("*.py"):
            text = py.read_text()
            for token in forbidden:
                assert token not in text, f"{token} found in {py}"
