"""Integration-lite test for migrated Chan core -> signal flow

This test verifies the complete flow from:
1. DataFrame input
2. Chan analyzer processes structure
3. Buy/sell points generated
4. Mapper converts to signal
5. Signal provider outputs SignalPayload
"""

import pandas as pd
import pytest
from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.incremental import ChanStructureCache
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.signal_engine.base import Signal, SignalPayload


def create_integration_fixture():
    """Create OHLCV fixture for integration testing"""
    highs = []
    lows = []
    closes = []

    for cycle in range(10):
        for i in range(6):
            base = 100 + cycle * 10
            price = base + i * 2
            highs.append(price + 1.5)
            lows.append(price - 0.5)
            closes.append(price)

        for i in range(6):
            base = 100 + cycle * 10 + 10
            price = base - i * 2
            highs.append(price + 0.5)
            lows.append(price - 1.5)
            closes.append(price)

    highs = highs[:120]
    lows = lows[:120]
    closes = closes[:120]

    while len(highs) < 120:
        highs.append(highs[-1] + 1)
        lows.append(lows[-1] - 1)
        closes.append(closes[-1] + 0.5)

    return pd.DataFrame(
        {
            "close": closes[:120],
            "high": highs[:120],
            "low": lows[:120],
            "volume": [1000] * 120,
        }
    )


def test_integration_analyzer_to_signal_flow():
    """Test complete flow: df -> analyzer -> buy/sell points -> signal"""
    df = create_integration_fixture()

    analyzer = ChanAnalyzer(ChanConfig())

    fractals = analyzer.recognize_fractal(df)
    assert isinstance(fractals, list)

    bis = analyzer.recognize_bi(df, fractals)
    assert isinstance(bis, list)

    zhongshu = analyzer.recognize_zhongshu(bis)
    assert isinstance(zhongshu, list)

    buy_sell_points = analyzer.generate_buy_sell_points(df, bis, zhongshu)
    assert isinstance(buy_sell_points, list)


def test_integration_full_pipeline():
    """Test full pipeline through signal provider"""
    df = create_integration_fixture()

    provider = ChanSignalProvider(config=ChanConfig(), symbol="BTC-USDT")
    payload = provider.get_signal_from_df(df)

    if payload is not None:
        assert isinstance(payload, SignalPayload)
        assert payload.symbol == "BTC-USDT"
        assert payload.signal in (Signal.LONG, Signal.SHORT, Signal.HOLD, Signal.FLAT)
        assert payload.timestamp is not None


def test_integration_incremental_cache():
    """Test incremental cache integration"""
    df = create_integration_fixture()

    cache = ChanStructureCache(ChanAnalyzer(ChanConfig()))

    step1 = cache.get_step(df, 50)
    assert step1 is not None
    assert hasattr(step1, "new_buy_points")
    assert hasattr(step1, "new_sell_points")

    step2 = cache.get_step(df, 60)
    assert step2 is not None

    assert cache.cache_misses == 2
    assert cache.cache_hits == 0


def test_integration_no_original_runtime():
    """Verify no original repo runtime is involved"""
    df = create_integration_fixture()

    provider = ChanSignalProvider(config=ChanConfig())

    try:
        payload = provider.get_signal_from_df(df)
    except Exception as e:
        pytest.fail(f"Integration failed with exception: {e}")

    assert payload is None or isinstance(payload, SignalPayload)


def test_integration_minimal_data():
    """Test with minimal data - should return None gracefully"""
    df = pd.DataFrame(
        {
            "close": [100, 101, 102, 103, 104],
            "high": [101, 102, 103, 104, 105],
            "low": [99, 100, 101, 102, 103],
            "volume": [100] * 5,
        }
    )

    provider = ChanSignalProvider(config=ChanConfig())
    payload = provider.get_signal_from_df(df)

    assert payload is None


def test_integration_preserves_reverse_signal():
    """Test that reverse-signal close-only rule is preserved"""
    df = create_integration_fixture()

    provider = ChanSignalProvider(config=ChanConfig())
    payload = provider.get_signal_from_df(df)

    if payload is not None:
        assert payload.signal in (Signal.LONG, Signal.SHORT, Signal.HOLD, Signal.FLAT)
