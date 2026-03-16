import json
import time
from pathlib import Path

from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.file_bridge import FileSignalBridge
from hummingbot_chan.signal_engine.validator import SignalValidator


def test_external_valid_signal_flow(tmp_path: Path):
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )

    signal_file = tmp_path / "signal.json"
    signal_file.write_text(
        json.dumps(
            {
                "version": "1",
                "signal_id": "sig-valid-123",
                "symbol": "BTC-USDT",
                "signal": "LONG",
                "timestamp": int(time.time()),
                "source": "chan",
            }
        )
    )

    bridge = FileSignalBridge(signal_file)
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)

    strategy = ChanPerpStrategy(
        config=config,
        signal_bridge=bridge,
        signal_validator=validator,
    )

    external_contract = strategy._fetch_and_validate_external_signal()
    assert external_contract is not None

    runtime_state = strategy.state_store.get_runtime_state()
    assert runtime_state is not None
    assert runtime_state.last_signal_id == "sig-valid-123"
    assert runtime_state.last_signal_source == "chan"
    assert runtime_state.signal_stale is False
    assert runtime_state.last_signal_validation_error is None

    payload = strategy._convert_to_signal_payload(external_contract)
    assert payload.signal.value == "LONG"


def test_stale_external_signal_no_action(tmp_path: Path):
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )

    signal_file = tmp_path / "signal.json"
    signal_file.write_text(
        json.dumps(
            {
                "version": "1",
                "signal_id": "sig-stale",
                "symbol": "BTC-USDT",
                "signal": "LONG",
                "timestamp": 1000000000,
                "source": "chan",
            }
        )
    )

    bridge = FileSignalBridge(signal_file)
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)

    strategy = ChanPerpStrategy(
        config=config,
        signal_bridge=bridge,
        signal_validator=validator,
    )

    external_contract = strategy._fetch_and_validate_external_signal()
    assert external_contract is None

    runtime_state = strategy.state_store.get_runtime_state()
    assert runtime_state is not None
    assert runtime_state.last_signal_id == "sig-stale"
    assert runtime_state.signal_stale is True
    assert runtime_state.last_signal_validation_error is not None
    assert "stale" in runtime_state.last_signal_validation_error.lower()


def test_invalid_symbol_external_signal_no_action(tmp_path: Path):
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )

    signal_file = tmp_path / "signal.json"
    signal_file.write_text(
        json.dumps(
            {
                "version": "1",
                "signal_id": "sig-wrong-sym",
                "symbol": "ETH-USDT",
                "signal": "LONG",
                "timestamp": int(time.time()),
                "source": "chan",
            }
        )
    )

    bridge = FileSignalBridge(signal_file)
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)

    strategy = ChanPerpStrategy(
        config=config,
        signal_bridge=bridge,
        signal_validator=validator,
    )

    external_contract = strategy._fetch_and_validate_external_signal()
    assert external_contract is None

    runtime_state = strategy.state_store.get_runtime_state()
    assert runtime_state is not None
    assert runtime_state.last_signal_id == "sig-wrong-sym"
    assert runtime_state.signal_stale is True
    assert runtime_state.last_signal_validation_error is not None
    assert "symbol" in runtime_state.last_signal_validation_error.lower()


def test_malformed_bridge_input_no_action(tmp_path: Path):
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )

    signal_file = tmp_path / "bad_signal.json"
    signal_file.write_text("not valid json at all")

    bridge = FileSignalBridge(signal_file)
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)

    strategy = ChanPerpStrategy(
        config=config,
        signal_bridge=bridge,
        signal_validator=validator,
    )

    external_contract = strategy._fetch_and_validate_external_signal()
    assert external_contract is None

    runtime_state = strategy.state_store.get_runtime_state()
    assert runtime_state is None


def test_missing_bridge_file_no_action(tmp_path: Path):
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )

    signal_file = tmp_path / "nonexistent.json"

    bridge = FileSignalBridge(signal_file)
    validator = SignalValidator(expected_symbol="BTC-USDT", max_age_seconds=60)

    strategy = ChanPerpStrategy(
        config=config,
        signal_bridge=bridge,
        signal_validator=validator,
    )

    external_contract = strategy._fetch_and_validate_external_signal()
    assert external_contract is None

    runtime_state = strategy.state_store.get_runtime_state()
    assert runtime_state is None
