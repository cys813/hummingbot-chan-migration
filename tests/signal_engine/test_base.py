from hummingbot_chan.signal_engine.base import Signal, SignalPayload


def test_signal_enum_values():
    assert Signal.LONG.value == "LONG"
    assert Signal.SHORT.value == "SHORT"
    assert Signal.FLAT.value == "FLAT"
    assert Signal.HOLD.value == "HOLD"


def test_signal_payload_creation():
    from datetime import datetime

    payload = SignalPayload(
        symbol="BTC-USDT",
        timestamp=datetime(2024, 1, 1, 0, 0, 0),
        signal=Signal.LONG,
        reason="test signal",
    )
    assert payload.symbol == "BTC-USDT"
    assert payload.signal == Signal.LONG
    assert payload.reason == "test signal"
