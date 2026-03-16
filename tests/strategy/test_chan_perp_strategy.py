from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.file_bridge import FileSignalBridge
from hummingbot_chan.signal_engine.validator import SignalValidator
import json
import time
from pathlib import Path


def test_strategy_initialization():
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )
    strategy = ChanPerpStrategy(config=config)
    assert strategy.config.symbol == "BTC-USDT"
    assert strategy.config.leverage == 3


def test_strategy_with_external_signal_bridge(tmp_path: Path):
    config = StrategyConfig(
        connector_name="binance_perpetual", symbol="BTC-USDT", leverage=3
    )

    signal_file = tmp_path / "signal.json"
    signal_file.write_text(
        json.dumps(
            {
                "version": "1",
                "signal_id": "sig-123",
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

    assert strategy.signal_bridge is not None
    assert strategy.signal_validator is not None

    external_contract = strategy._fetch_and_validate_external_signal()
    assert external_contract is not None
    assert external_contract.signal_id == "sig-123"
    assert external_contract.signal == "LONG"

    payload = strategy._convert_to_signal_payload(external_contract)
    assert payload.symbol == "BTC-USDT"
    assert payload.signal.value == "LONG"
