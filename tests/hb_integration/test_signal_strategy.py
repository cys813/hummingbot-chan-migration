import pandas as pd
import pytest
from hummingbot_chan.hb_integration.signal_strategy import (
    HummingbotSignalStrategy,
    SignalDecision,
)
from hummingbot_chan.signal_engine.base import Signal


def test_signal_strategy_stores_symbol():
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT")
    assert strategy.symbol == "BTC-USDT"


def test_signal_strategy_stores_config():
    from hummingbot_chan.chan_core.models import ChanConfig

    config = ChanConfig(min_bars=30)
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT", chan_config=config)
    assert strategy.config.min_bars == 30


def test_signal_strategy_has_provider():
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT")
    assert strategy.provider is not None


def test_signal_decision_dataclass():
    decision = SignalDecision(
        signal=Signal.LONG,
        reason="Test signal",
        bar_idx=100,
        price=50000.0,
    )
    assert decision.signal == Signal.LONG
    assert decision.bar_idx == 100


def test_signal_strategy_evaluate_insufficient_bars():
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT", min_bars=50)
    df = pd.DataFrame(
        {
            "close": [100, 101, 102],
            "high": [103, 104, 105],
            "low": [99, 100, 101],
            "volume": [10, 10, 10],
        }
    )
    decision = strategy.evaluate(df)
    assert decision.signal is None
    assert "Insufficient" in decision.reason


def test_signal_strategy_evaluate_returns_decision():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT", min_bars=50)
    decision = strategy.evaluate(df)
    assert isinstance(decision, SignalDecision)
    assert decision.bar_idx == 99
    assert decision.price == 199.0


def test_get_current_signal_convenience():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    strategy = HummingbotSignalStrategy(symbol="BTC-USDT", min_bars=50)
    signal = strategy.get_current_signal(df)
    assert signal is None or signal in (Signal.LONG, Signal.SHORT)
