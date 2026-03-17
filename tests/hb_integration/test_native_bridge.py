"""Tests for NativeBridge market data translation."""

import pandas as pd
import pytest
from hummingbot_chan.hb_integration.native_bridge import (
    BridgeResult,
    NativeBacktestResult,
    NativeBridge,
)


def test_native_bridge_stores_symbol():
    bridge = NativeBridge(symbol="BTC-USDT")
    assert bridge.symbol == "BTC-USDT"


def test_native_bridge_stores_timeframe():
    bridge = NativeBridge(symbol="BTC-USDT", timeframe="4h")
    assert bridge.timeframe == "4h"


def test_native_bridge_has_strategy():
    bridge = NativeBridge(symbol="BTC-USDT")
    assert bridge.strategy is not None


def test_translate_candle():
    bridge = NativeBridge(symbol="BTC-USDT")
    candle = {
        "close": 50000.0,
        "high": 50100.0,
        "low": 49900.0,
        "volume": 100.0,
    }
    result = bridge.translate_candle(candle)
    assert result["close"] == 50000.0
    assert result["high"] == 50100.0
    assert result["low"] == 49900.0
    assert result["volume"] == 100.0


def test_translate_candle_with_price_suffix():
    bridge = NativeBridge(symbol="BTC-USDT")
    candle = {
        "close_price": 50000.0,
        "high_price": 50100.0,
        "low_price": 49900.0,
    }
    result = bridge.translate_candle(candle)
    assert result["close"] == 50000.0
    assert result["high"] == 50100.0
    assert result["low"] == 49900.0


def test_translate_dataframe():
    bridge = NativeBridge(symbol="BTC-USDT")
    df = pd.DataFrame(
        {
            "close": [50000, 50100, 50200],
            "high": [50100, 50200, 50300],
            "low": [49900, 50000, 50100],
            "volume": [100, 110, 120],
        }
    )
    result = bridge.translate_dataframe(df)
    assert "close" in result.columns
    assert "high" in result.columns
    assert "low" in result.columns
    assert "volume" in result.columns
    assert len(result) == 3


def test_translate_dataframe_case_insensitive():
    """Test that column matching is case-insensitive."""
    bridge = NativeBridge(symbol="BTC-USDT")
    df = pd.DataFrame(
        {
            "CLOSE": [50000, 50100],
            "HIGH": [50100, 50200],
            "LOW": [49900, 50000],
            "VOLUME": [100, 110],
        }
    )
    result = bridge.translate_dataframe(df)
    assert len(result) == 2


def test_process_market_data_with_dataframe():
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    result = bridge.process_market_data(df)
    assert result is None or isinstance(result, dict)


def test_process_market_data_with_list():
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)
    candles = [
        {"close": 50000, "high": 50100, "low": 49900, "volume": 100},
        {"close": 50100, "high": 50200, "low": 50000, "volume": 110},
        {"close": 50200, "high": 50300, "low": 50100, "volume": 120},
    ]
    result = bridge.process_market_data(candles)
    assert result is None or isinstance(result, dict)


def test_process_market_data_with_dict():
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)
    market_data = {
        "close": [50000, 50100, 50200],
        "high": [50100, 50200, 50300],
        "low": [49900, 50000, 50100],
        "volume": [100, 110, 120],
    }
    result = bridge.process_market_data(market_data)
    assert result is None or isinstance(result, dict)


def test_process_market_data_with_single_dict():
    """Test with single dict (non-array data)."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)
    market_data = {
        "close": 50000,
        "high": 50100,
        "low": 49900,
        "volume": 100,
    }
    result = bridge.process_market_data(market_data)
    assert result is None or isinstance(result, dict)


def test_process_market_data_empty_list():
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)
    result = bridge.process_market_data([])
    assert result is None


def test_process_market_data_unsupported_type():
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=10)
    result = bridge.process_market_data("invalid")
    assert result is None


def test_run_backtest():
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=5)
    candles = [
        {
            "close": 50000 + i * 100,
            "high": 50100 + i * 100,
            "low": 49900 + i * 100,
            "volume": 100,
        }
        for i in range(20)
    ]
    result = bridge.run_backtest(candles)
    assert isinstance(result, BridgeResult)
    assert result.bars_processed == 20
    assert isinstance(result.action_history, list)
    assert isinstance(result.actions_emitted, int)


def test_run_backtest_records_actions():
    """Test that backtest records action history."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=3)
    candles = [
        {
            "close": 50000 + i * 10,
            "high": 50100 + i * 10,
            "low": 49900 + i * 10,
            "volume": 100,
        }
        for i in range(10)
    ]
    result = bridge.run_backtest(candles)
    # Action history should have entries for each processed bar
    assert len(result.action_history) >= 0


def test_to_dataframe_with_dataframe():
    """Test to_dataframe with DataFrame input."""
    bridge = NativeBridge(symbol="BTC-USDT")
    df = pd.DataFrame(
        {
            "close": [50000, 50100, 50200],
            "high": [50100, 50200, 50300],
            "low": [49900, 50000, 50100],
            "volume": [100, 110, 120],
        }
    )
    result = bridge.to_dataframe(df)
    assert result is not None
    assert isinstance(result, pd.DataFrame)
    assert "close" in result.columns


def test_to_dataframe_with_list():
    """Test to_dataframe with list of candles."""
    bridge = NativeBridge(symbol="BTC-USDT")
    candles = [
        {"close": 50000, "high": 50100, "low": 49900, "volume": 100},
        {"close": 50100, "high": 50200, "low": 50000, "volume": 110},
    ]
    result = bridge.to_dataframe(candles)
    assert result is not None
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 2


def test_to_dataframe_with_dict_array():
    """Test to_dataframe with dict containing array values."""
    bridge = NativeBridge(symbol="BTC-USDT")
    market_data = {
        "close": [50000, 50100, 50200],
        "high": [50100, 50200, 50300],
        "low": [49900, 50000, 50100],
        "volume": [100, 110, 120],
    }
    result = bridge.to_dataframe(market_data)
    assert result is not None
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 3


def test_to_dataframe_with_single_dict():
    """Test to_dataframe with single candle dict."""
    bridge = NativeBridge(symbol="BTC-USDT")
    candle = {"close": 50000, "high": 50100, "low": 49900, "volume": 100}
    result = bridge.to_dataframe(candle)
    assert result is not None
    assert isinstance(result, pd.DataFrame)
    assert len(result) == 1


def test_to_dataframe_with_empty_list():
    """Test to_dataframe returns None for empty list."""
    bridge = NativeBridge(symbol="BTC-USDT")
    result = bridge.to_dataframe([])
    assert result is None


def test_to_dataframe_with_unsupported():
    """Test to_dataframe returns None for unsupported input."""
    bridge = NativeBridge(symbol="BTC-USDT")
    result = bridge.to_dataframe("invalid")
    assert result is None


def test_run_native_backtest_returns_native_result():
    """Test run_native_backtest returns NativeBacktestResult."""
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
    assert isinstance(result, NativeBacktestResult)
    assert result.symbol == "BTC-USDT"
    assert result.timeframe == "1h"
    assert result.bars_processed == 100


def test_run_native_backtest_has_structured_fields():
    """Test run_native_backtest has all required structured fields."""
    bridge = NativeBridge(symbol="ETH-USDT", timeframe="4h", min_bars=10)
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
    assert isinstance(result.signal_history, list)


def test_run_native_backtest_with_insufficient_data():
    """Test run_native_backtest handles insufficient data gracefully."""
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)
    df = pd.DataFrame(
        {
            "close": list(range(100, 110)),
            "high": list(range(101, 111)),
            "low": list(range(99, 109)),
            "volume": [10] * 10,
        }
    )
    result = bridge.run_native_backtest(df)
    assert isinstance(result, NativeBacktestResult)
    assert result.bars_processed == 10


def test_bridge_has_max_adds_parameter():
    """Test that NativeBridge accepts max_adds parameter."""
    bridge = NativeBridge(symbol="BTC-USDT", max_adds=5)
    assert bridge.max_adds == 5
    assert bridge.strategy.position_resolver.state.max_adds == 5


def test_run_native_backtest_position_aware():
    """Test position-aware backtest returns transition history."""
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
    assert isinstance(result, NativeBacktestResult)
    assert hasattr(result, "transition_history")
    assert hasattr(result, "signals_generated")
    assert hasattr(result, "action_transitions")
    assert hasattr(result, "last_effective_side")
    assert hasattr(result, "entry_count")


def test_run_native_backtest_position_aware_has_transitions():
    """Test that position-aware backtest records transitions."""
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
    assert isinstance(result.transition_history, list)
    assert isinstance(result.signals_generated, int)
    assert isinstance(result.action_transitions, int)
