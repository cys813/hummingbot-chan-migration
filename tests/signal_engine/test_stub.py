from hummingbot_chan.signal_engine.stub import StubSignalProvider
from hummingbot_chan.signal_engine.base import Signal


def test_stub_provider_returns_configured_signal():
    provider = StubSignalProvider(symbol="BTC-USDT", fixed_signal=Signal.LONG)
    payload = provider.get_signal()
    assert payload.symbol == "BTC-USDT"
    assert payload.signal == Signal.LONG
    assert payload.reason == "stub"


def test_stub_provider_cycles_through_signals():
    provider = StubSignalProvider(
        symbol="BTC-USDT", cycle_signals=[Signal.LONG, Signal.SHORT, Signal.FLAT]
    )
    signals = [provider.get_signal().signal for _ in range(3)]
    assert signals == [Signal.LONG, Signal.SHORT, Signal.FLAT]
