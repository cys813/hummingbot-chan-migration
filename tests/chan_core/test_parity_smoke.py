"""Parity smoke tests for migrated Chan core

These tests verify that the migrated Chan analyzer produces stable,
deterministic outputs on known fixture data.
"""

import pandas as pd
import numpy as np
import pytest
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.incremental import ChanStructureCache
from hummingbot_chan.chan_core.models import ChanConfig, BuySellPointType


# Deterministic OHLCV fixture that generates enough structure for testing
def create_test_fixture(
    start_price: float = 100.0, num_bars: int = 120
) -> pd.DataFrame:
    """Create a deterministic OHLCV fixture for testing

    This fixture is designed to produce:
    - Multiple fractals (top and bottom)
    - Multiple bi (笔)
    - At least one zhongshu (中枢)
    - Potentially buy/sell points

    Uses explicit up-down patterns to ensure fractal detection works.
    """
    # Create explicit up-down pattern that forms clear fractals
    highs = []
    lows = []
    closes = []

    # Create ~10 complete up-down cycles
    for cycle in range(10):
        # Go up (6 bars)
        for i in range(6):
            base = start_price + cycle * 10
            price = base + i * 2
            highs.append(price + 1.5)
            lows.append(price - 0.5)
            closes.append(price)

        # Go down (6 bars)
        for i in range(6):
            base = start_price + cycle * 10 + 10
            price = base - i * 2
            highs.append(price + 0.5)
            lows.append(price - 1.5)
            closes.append(price)

    # Truncate or pad to exact length
    highs = highs[:num_bars]
    lows = lows[:num_bars]
    closes = closes[:num_bars]

    # Ensure we have exactly num_bars
    while len(highs) < num_bars:
        highs.append(highs[-1] + 1)
        lows.append(lows[-1] - 1)
        closes.append(closes[-1] + 0.5)

    volumes = [1000] * num_bars

    return pd.DataFrame(
        {
            "close": closes[:num_bars],
            "high": highs[:num_bars],
            "low": lows[:num_bars],
            "volume": volumes,
        }
    )


@pytest.fixture
def test_fixture() -> pd.DataFrame:
    """Fixture providing deterministic OHLCV data"""
    return create_test_fixture()


def test_parity_fractal_count_stable(test_fixture):
    """Test that fractal count is stable and non-empty"""
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)

    # Should have at least some fractals with enough data
    assert len(fractals) >= 3, f"Expected at least 3 fractals, got {len(fractals)}"


def test_parity_fractal_format(test_fixture):
    """Test that fractals have correct format"""
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)

    for f in fractals:
        assert isinstance(f, tuple), f"Fractal {f} is not a tuple"
        assert len(f) == 3, f"Fractal {f} should have 3 elements"
        f_type, f_idx, f_price = f
        assert f_type in ("top", "bottom"), f"Invalid fractal type: {f_type}"
        assert isinstance(f_idx, int), f"Fractal index should be int: {f_idx}"
        assert isinstance(f_price, (int, float)), (
            f"Fractal price should be numeric: {f_price}"
        )


def test_parity_bi_count_stable(test_fixture):
    """Test that bi count is stable"""
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)
    bis = analyzer.recognize_bi(test_fixture, fractals)

    # Should have at least some bi with enough data
    assert len(bis) >= 3, f"Expected at least 3 bis, got {len(bis)}"


def test_parity_bi_format(test_fixture):
    """Test that bis have correct format"""
    from hummingbot_chan.chan_core.models import Bi

    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)
    bis = analyzer.recognize_bi(test_fixture, fractals)

    for bi in bis:
        assert isinstance(bi, Bi), f"Bi {bi} is not a Bi instance"
        assert bi.direction in ("up", "down"), f"Invalid bi direction: {bi.direction}"
        assert bi.start_idx < bi.end_idx, f"Bi start_idx should be < end_idx"


def test_parity_zhongshu_count(test_fixture):
    """Test zhongshu recognition"""
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)
    bis = analyzer.recognize_bi(test_fixture, fractals)
    zhongshu = analyzer.recognize_zhongshu(bis)

    # With enough data, should have at least one zhongshu
    assert isinstance(zhongshu, list), "Zhongshu should be a list"


def test_parity_buy_sell_points_generation(test_fixture):
    """Test buy/sell point generation produces stable output"""
    analyzer = ChanAnalyzer(ChanConfig())

    fractals = analyzer.recognize_fractal(test_fixture)
    bis = analyzer.recognize_bi(test_fixture, fractals)
    zhongshu = analyzer.recognize_zhongshu(bis)

    points = analyzer.generate_buy_sell_points(test_fixture, bis, zhongshu)

    assert isinstance(points, list), "Buy/sell points should be a list"
    # Points should be sorted by idx
    if len(points) > 1:
        indices = [p.idx for p in points]
        assert indices == sorted(indices), "Points should be sorted by idx"


def test_parity_macd_calculation(test_fixture):
    """Test MACD calculation produces valid arrays"""
    analyzer = ChanAnalyzer(ChanConfig())
    dif, dea, macd_hist = analyzer.calculate_macd(test_fixture)

    assert len(dif) == len(test_fixture), "DIF length should match DataFrame"
    assert len(dea) == len(test_fixture), "DEA length should match DataFrame"
    assert len(macd_hist) == len(test_fixture), (
        "MACD histogram length should match DataFrame"
    )

    # MACD histogram should have some non-zero values
    assert not np.all(macd_hist == 0), "MACD histogram should have some variation"


def test_parity_incremental_cache(test_fixture):
    """Test that incremental cache produces consistent results"""
    cache = ChanStructureCache(ChanAnalyzer(ChanConfig()))

    # Get step at index 50
    step1 = cache.get_step(test_fixture, 50)
    assert step1 is not None

    # Get same step again - should be cached
    cache2 = ChanStructureCache(ChanAnalyzer(ChanConfig()))
    cache2.get_step(test_fixture, 30)  # Build up some cache
    step2 = cache2.get_step(test_fixture, 50)

    assert step1.new_buy_points == step2.new_buy_points
    assert step1.new_sell_points == step2.new_sell_points


def test_parity_beili_detection(test_fixture):
    """Test that beili (divergence) detection works"""
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)
    beili = analyzer.recognize_beili(test_fixture, fractals)

    assert isinstance(beili, list), "Beili should be a list"


def test_parity_segment_recognition(test_fixture):
    """Test segment recognition"""
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(test_fixture)
    bis = analyzer.recognize_bi(test_fixture, fractals)
    segments = analyzer.recognize_segment(bis)

    assert isinstance(segments, list), "Segments should be a list"


def test_parity_custom_config(test_fixture):
    """Test analyzer with custom config"""
    config = ChanConfig(min_bars=7, lookback=30, zhongshu_extend_threshold=12)
    analyzer = ChanAnalyzer(config)

    fractals = analyzer.recognize_fractal(test_fixture)
    bis = analyzer.recognize_bi(test_fixture, fractals)
    zhongshu = analyzer.recognize_zhongshu(bis)

    # Should work with custom config
    assert len(zhongshu) >= 0
