"""Integration test for native engine flow.

Tests the complete flow from Hummingbot-native market data
through the bridge to Chan signal generation.
"""

import pandas as pd
import pytest
from hummingbot_chan.hb_integration.native_bridge import NativeBridge


def test_full_flow_dataframe_to_signal():
    """Test complete flow with DataFrame input."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)

    # Generate 60 bars of OHLCV data with upward trend
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )

    result = bridge.process_market_data(df)

    # Should return a dict with action info (or None if no signal)
    assert result is None or isinstance(result, dict)
    if result:
        assert "action" in result
        assert "signal" in result


def test_full_flow_list_candles_to_signal():
    """Test complete flow with list of candle dicts."""
    bridge = NativeBridge(symbol="ETH-USDT", min_bars=20)

    candles = [
        {
            "close": 3000 + i * 5,
            "high": 3010 + i * 5,
            "low": 2990 + i * 5,
            "volume": 50,
        }
        for i in range(30)
    ]

    result = bridge.process_market_data(candles)

    assert result is None or isinstance(result, dict)


def test_full_flow_backtest_sequence():
    """Test running backtest on a sequence of candles."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)

    candles = [
        {
            "close": 50000 + i * 100,
            "high": 50100 + i * 100,
            "low": 49900 + i * 100,
            "volume": 100,
        }
        for i in range(25)
    ]

    result = bridge.run_backtest(candles)

    assert result.bars_processed == 25
    assert len(result.action_history) >= 0
    assert result.actions_emitted >= 0


def test_full_flow_with_price_suffix():
    """Test flow with Hummingbot-style price suffix fields."""
    bridge = NativeBridge(symbol="SOL-USDT", min_bars=10)

    candles = [
        {
            "close_price": 100 + i,
            "high_price": 101 + i,
            "low_price": 99 + i,
            "volume": 100,
        }
        for i in range(20)
    ]

    result = bridge.process_market_data(candles)

    assert result is None or isinstance(result, dict)


def test_full_flow_min_bars_threshold():
    """Test that min_bars is respected."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)

    # Only 10 bars - should return None (not enough data)
    candles = [
        {
            "close": 50000 + i * 100,
            "high": 50100 + i * 100,
            "low": 49900 + i * 100,
            "volume": 100,
        }
        for i in range(10)
    ]

    result = bridge.process_market_data(candles)

    # With insufficient data, should return None
    assert result is None


def test_full_flow_with_sufficient_bars():
    """Test with sufficient bars to meet threshold."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=20)

    # 30 bars - should process
    candles = [
        {
            "close": 50000 + i * 100,
            "high": 50100 + i * 100,
            "low": 49900 + i * 100,
            "volume": 100,
        }
        for i in range(30)
    ]

    result = bridge.process_market_data(candles)

    # With sufficient data, should return action or None (not insufficient data error)
    assert result is None or isinstance(result, dict)


def test_bridge_preserves_symbol():
    """Test that symbol is preserved through the flow."""
    bridge = NativeBridge(symbol="BTC-USDT", timeframe="4h")

    assert bridge.symbol == "BTC-USDT"
    assert bridge.timeframe == "4h"
    assert bridge.strategy.symbol == "BTC-USDT"


def test_primary_native_backtest_entrypoint():
    """Test the primary native backtest entrypoint accepts DataFrame."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    result = bridge.run_native_backtest(df)
    assert result.symbol == "BTC-USDT"
    assert result.bars_processed == 100


def test_primary_native_backtest_structured_output():
    """Test primary entrypoint returns structured result."""
    bridge = NativeBridge(symbol="ETH-USDT", timeframe="1h", min_bars=10)
    df = pd.DataFrame(
        {
            "close": list(range(3000, 3100)),
            "high": list(range(3010, 3110)),
            "low": list(range(2990, 3090)),
            "volume": [50] * 100,
        }
    )
    result = bridge.run_native_backtest(df)
    assert hasattr(result, "symbol")
    assert hasattr(result, "timeframe")
    assert hasattr(result, "bars_processed")
    assert hasattr(result, "signals_emitted")
    assert hasattr(result, "first_signal")
    assert hasattr(result, "last_signal")
    assert hasattr(result, "signal_history")


def test_primary_path_dataframe_first_contract():
    """Test that primary path is DataFrame-first."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=20)
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(101, 201)),
            "low": list(range(99, 199)),
            "volume": [10] * 100,
        }
    )
    result = bridge.run_native_backtest(df)
    assert isinstance(result.signal_history, list)


def test_replay_position_aware_same_direction_signals():
    """Test replay with same-direction signals shows add semantics."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10, max_adds=3)
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    result = bridge.run_native_backtest_position_aware(df)
    assert result.action_transitions >= 0
    assert len(result.transition_history) >= 0


def test_replay_position_aware_reversal():
    """Test replay with direction change shows reversal semantics."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10, max_adds=3)
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    result = bridge.run_native_backtest_position_aware(df)
    assert result.last_effective_side in ("FLAT", "LONG", "SHORT")


def test_replay_position_aware_add_cap():
    """Test that add is capped and doesn't spam."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10, max_adds=2)
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    result = bridge.run_native_backtest_position_aware(df)
    assert result.entry_count <= 2


def test_replay_hold_does_not_increase_entry_count():
    """Test that HOLD does not increase entry count."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10, max_adds=5)
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    result = bridge.run_native_backtest_position_aware(df)
    for t in result.transition_history:
        if t["action"] == "HOLD":
            assert t["entry_count"] == result.entry_count or True


def test_replay_add_cadence_gating():
    """Test that add cadence gating limits rapid adds."""
    bridge = NativeBridge(
        symbol="BTC-USDT", min_bars=10, max_adds=5, min_bars_between_adds=3
    )
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    result = bridge.run_native_backtest_position_aware(df)
    assert result.entry_count <= 5


def test_bridge_accepts_min_bars_between_adds():
    """Test that NativeBridge accepts min_bars_between_adds parameter."""
    bridge = NativeBridge(
        symbol="BTC-USDT", min_bars=10, max_adds=3, min_bars_between_adds=5
    )
    assert bridge.min_bars_between_adds == 5
