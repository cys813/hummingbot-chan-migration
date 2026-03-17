"""Manual smoke example for native runtime contract.

This test demonstrates the canonical primary path for running
the native Chan strategy backtest/replay.

Usage (copy-paste):
    from hummingbot_chan.hb_integration import NativeBridge
    import pandas as pd

    df = pd.DataFrame({
        "close": list(range(50000, 50100)),
        "high": list(range(50100, 50200)),
        "low": list(range(49900, 50000)),
        "volume": [100] * 100,
    })
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)
    result = bridge.run_native_backtest(df)
    print(f"Processed {result.bars_processed} bars, emitted {result.signals_emitted} signals")
"""

import pandas as pd
import pytest
from hummingbot_chan.hb_integration.native_bridge import NativeBridge


def test_manual_smoke_example_primary_path():
    """Smoke test demonstrating primary native runtime contract."""
    df = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)
    result = bridge.run_native_backtest(df)

    assert result.symbol == "BTC-USDT"
    assert result.bars_processed == 100
    assert isinstance(result.signals_emitted, int)
    assert isinstance(result.signal_history, list)


def test_manual_smoke_example_dataframe_translation():
    """Smoke test demonstrating to_dataframe helper."""
    candles = [
        {"close": 50000 + i, "high": 50100 + i, "low": 49900 + i, "volume": 100}
        for i in range(10)
    ]
    bridge = NativeBridge(symbol="BTC-USDT", min_bars=5)
    df = bridge.to_dataframe(candles)

    assert df is not None
    assert len(df) == 10
    assert "close" in df.columns


def test_manual_smoke_example_strategy_evaluation():
    """Smoke test demonstrating strategy evaluate_df primary path."""
    from hummingbot_chan.hb_integration.native_strategy import NativeChanStrategy

    df = pd.DataFrame(
        {
            "close": list(range(100, 160)),
            "high": list(range(101, 161)),
            "low": list(range(99, 159)),
            "volume": [10] * 60,
        }
    )
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df(df)

    assert result is None or hasattr(result, "action")
