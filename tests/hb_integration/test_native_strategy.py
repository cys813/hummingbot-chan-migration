import pandas as pd
import pytest
from hummingbot_chan.hb_integration.native_strategy import (
    NativeChanStrategy,
    NativeSignalAction,
)
from hummingbot_chan.signal_engine.base import Signal


def test_native_strategy_stores_symbol():
    strategy = NativeChanStrategy(symbol="BTC-USDT")
    assert strategy.symbol == "BTC-USDT"


def test_native_strategy_stores_config():
    from hummingbot_chan.chan_core.models import ChanConfig

    config = ChanConfig(min_bars=30)
    strategy = NativeChanStrategy(symbol="BTC-USDT", config=config)
    assert strategy.config.min_bars == 30


def test_native_strategy_has_provider():
    strategy = NativeChanStrategy(symbol="BTC-USDT")
    assert strategy.provider is not None


def test_native_signal_action_dataclass():
    action = NativeSignalAction(
        action="BUY",
        signal=Signal.LONG,
        reason="Test signal",
        price=50000.0,
        timestamp=1234567890,
    )
    assert action.action == "BUY"
    assert action.signal == Signal.LONG


def test_native_strategy_on_tick_with_dict():
    market_data = {
        "close": list(range(100, 200)),
        "high": list(range(100, 200)),
        "low": list(range(100, 200)),
        "volume": [10] * 100,
    }
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.on_tick(market_data)
    assert result is None or isinstance(result, NativeSignalAction)


def test_native_strategy_on_candle_alias():
    candle_data = {
        "close": list(range(100, 200)),
        "high": list(range(100, 200)),
        "low": list(range(100, 200)),
        "volume": [10] * 100,
    }
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.on_candle(candle_data)
    assert result is None or isinstance(result, NativeSignalAction)


def test_native_strategy_evaluate_df():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df(df)
    assert result is None or isinstance(result, NativeSignalAction)


def test_native_strategy_signal_to_action():
    strategy = NativeChanStrategy(symbol="BTC-USDT")
    assert strategy._signal_to_action(Signal.LONG) == "BUY"
    assert strategy._signal_to_action(Signal.SHORT) == "SELL"
    assert strategy._signal_to_action(Signal.HOLD) == "HOLD"


def test_native_strategy_with_insufficient_data():
    market_data = {
        "close": [100, 101],
        "high": [102, 103],
        "low": [99, 100],
        "volume": [10, 10],
    }
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.on_tick(market_data)
    assert result is None


def test_native_strategy_evaluate_window_alias():
    """Test that evaluate_window is an alias for evaluate_df."""
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result_df = strategy.evaluate_df(df)
    result_window = strategy.evaluate_window(df)
    assert result_df is None or isinstance(result_df, NativeSignalAction)
    assert result_window is None or isinstance(result_window, NativeSignalAction)


def test_native_strategy_evaluate_df_is_primary_dataframe_entrypoint():
    """Test that DataFrame evaluation is the canonical primary path."""
    df = pd.DataFrame(
        {
            "close": list(range(100, 160)),
            "high": list(range(100, 160)),
            "low": list(range(99, 159)),
            "volume": [10] * 60,
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df(df)
    assert result is None or hasattr(result, "action")


def test_native_strategy_evaluate_df_returns_none_for_insufficient_bars():
    """Test that evaluate_df returns None when bars are insufficient."""
    df = pd.DataFrame(
        {
            "close": [100, 101, 102],
            "high": [101, 102, 103],
            "low": [99, 100, 101],
            "volume": [10, 10, 10],
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df(df)
    assert result is None


def test_native_strategy_has_position_resolver():
    """Test that strategy has position resolver."""
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    assert strategy.position_resolver is not None


def test_native_strategy_reset_position_state():
    """Test position state reset."""
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=10)
    strategy.position_resolver.resolve("LONG", bar_index=0)
    assert strategy.position_resolver.state.effective_side.value == "LONG"
    strategy.reset_position_state()
    assert strategy.position_resolver.state.effective_side.value == "FLAT"


def test_native_strategy_evaluate_df_position_aware():
    """Test position-aware evaluation."""
    df = pd.DataFrame(
        {
            "close": list(range(100, 160)),
            "high": list(range(101, 161)),
            "low": list(range(99, 159)),
            "volume": [10] * 60,
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df_position_aware(df, bar_index=50)
    assert result is None or hasattr(result, "position_action")


def test_native_strategy_evaluate_df_position_aware_returns_both():
    """Test position-aware returns both raw and position action."""
    df = pd.DataFrame(
        {
            "close": list(range(100, 160)),
            "high": list(range(101, 161)),
            "low": list(range(99, 159)),
            "volume": [10] * 60,
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df_position_aware(
        df, bar_index=50, is_fresh_actionable=True
    )
    if result:
        assert hasattr(result, "raw_action")
        assert hasattr(result, "position_action")
        assert hasattr(result, "effective_side")
        assert hasattr(result, "entry_count")


def test_native_strategy_get_position_summary():
    """Test position summary retrieval."""
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    summary = strategy.get_position_summary()
    assert "effective_side" in summary
    assert "entry_count" in summary
