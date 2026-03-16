from hummingbot_chan.signal_engine.contract import ChanSignalContract
from hummingbot_chan.signal_engine.validator import SignalValidator


def test_validator_accepts_fresh_matching_signal():
    import time

    payload = ChanSignalContract(
        version="1",
        signal_id="abc",
        symbol="BTC-USDT",
        signal="LONG",
        timestamp=int(time.time()),
        source="chan",
    )
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)
    valid, reason = validator.validate(payload)
    assert valid is True
    assert reason is None


def test_validator_rejects_stale_timestamp():
    payload = ChanSignalContract(
        version="1",
        signal_id="abc",
        symbol="BTC-USDT",
        signal="LONG",
        timestamp=1000000000,
        source="chan",
    )
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)
    valid, reason = validator.validate(payload)
    assert valid is False
    assert "stale" in reason.lower()


def test_validator_rejects_wrong_symbol():
    import time

    payload = ChanSignalContract(
        version="1",
        signal_id="abc",
        symbol="ETH-USDT",
        signal="LONG",
        timestamp=int(time.time()),
        source="chan",
    )
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)
    valid, reason = validator.validate(payload)
    assert valid is False
    assert "symbol" in reason.lower()


def test_validator_rejects_unsupported_version():
    import time

    payload = ChanSignalContract(
        version="2",
        signal_id="abc",
        symbol="BTC-USDT",
        signal="LONG",
        timestamp=int(time.time()),
        source="chan",
    )
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)
    valid, reason = validator.validate(payload)
    assert valid is False
    assert "version" in reason.lower()


def test_validator_rejects_unsupported_signal_value():
    import time

    payload = ChanSignalContract(
        version="1",
        signal_id="abc",
        symbol="BTC-USDT",
        signal="INVALID",
        timestamp=int(time.time()),
        source="chan",
    )
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)
    valid, reason = validator.validate(payload)
    assert valid is False
    assert "signal" in reason.lower()
