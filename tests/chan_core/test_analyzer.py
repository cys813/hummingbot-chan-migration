import pandas as pd
import numpy as np
import pytest
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.models import (
    BeiliType,
    Bi,
    BuySellPointType,
    ChanConfig,
    Zhongshu,
)


def test_analyzer_recognize_fractal_returns_list():
    """Test that recognize_fractal returns a list"""
    df = pd.DataFrame(
        {
            "high": [1, 3, 2, 4, 1],
            "low": [0, 1, 0.5, 2, 0.2],
            "close": [0.8, 2.5, 1.2, 3.5, 0.5],
            "volume": [10, 11, 12, 13, 14],
        }
    )
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(df)
    assert isinstance(fractals, list)


def test_analyzer_recognize_fractal_detects_patterns():
    """Test that fractal detection finds valid patterns"""
    # Create a clear top fractal pattern: middle is highest
    # high: 100, 110, 105 (middle highest)
    df = pd.DataFrame(
        {
            "high": [100, 110, 105, 100, 95],
            "low": [90, 100, 95, 90, 85],
            "close": [95, 105, 100, 95, 90],
            "volume": [10, 11, 12, 13, 14],
        }
    )
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(df)
    # Should detect at least one fractal
    assert len(fractals) >= 1


def test_analyzer_recognize_bi_returns_list():
    """Test that recognize_bi returns a list of Bi objects"""
    df = pd.DataFrame(
        {
            "high": [100, 110, 90, 105, 80, 95, 70, 85, 60, 75],
            "low": [90, 100, 80, 95, 70, 85, 60, 75, 50, 65],
            "close": [95, 105, 85, 100, 75, 90, 65, 80, 55, 70],
            "volume": [10] * 10,
        }
    )
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(df)
    bis = analyzer.recognize_bi(df, fractals)
    assert isinstance(bis, list)
    if len(bis) > 0:
        assert isinstance(bis[0], Bi)


def test_analyzer_calculate_macd_returns_arrays():
    """Test that calculate_macd returns numpy arrays"""
    df = pd.DataFrame(
        {
            "close": [100 + i * 0.5 for i in range(30)],
            "high": [102 + i * 0.5 for i in range(30)],
            "low": [98 + i * 0.5 for i in range(30)],
            "volume": [10] * 30,
        }
    )
    analyzer = ChanAnalyzer(ChanConfig())
    dif, dea, macd_hist = analyzer.calculate_macd(df)
    assert isinstance(dif, np.ndarray)
    assert isinstance(dea, np.ndarray)
    assert isinstance(macd_hist, np.ndarray)
    assert len(dif) == len(df)
    assert len(dea) == len(df)
    assert len(macd_hist) == len(df)


def test_analyzer_empty_df_returns_empty():
    """Test that empty or minimal df returns empty lists"""
    analyzer = ChanAnalyzer(ChanConfig())
    df = pd.DataFrame({"high": [], "low": [], "close": [], "volume": []})
    fractals = analyzer.recognize_fractal(df)
    assert fractals == []


def test_analyzer_zhongshu_requires_min_bis():
    """Test that zhongshu recognition needs minimum 3 bis"""
    analyzer = ChanAnalyzer(ChanConfig())
    # Empty bis list
    zhongshu = analyzer.recognize_zhongshu([])
    assert zhongshu == []


def test_analyzer_with_custom_config():
    """Test analyzer with custom configuration"""
    config = ChanConfig(min_bars=7, lookback=30)
    analyzer = ChanAnalyzer(config)
    assert analyzer.config.min_bars == 7
    assert analyzer.config.lookback == 30


def test_analyzer_recognize_beili_returns_list():
    """Test that recognize_beili returns list of Beili objects"""
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(df)
    beili = analyzer.recognize_beili(df, fractals)
    assert isinstance(beili, list)


def test_analyzer_generate_buy_sell_points_returns_list():
    """Test that generate_buy_sell_points returns list"""
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    analyzer = ChanAnalyzer(ChanConfig())
    fractals = analyzer.recognize_fractal(df)
    bis = analyzer.recognize_bi(df, fractals)
    zhongshu = analyzer.recognize_zhongshu(bis)
    points = analyzer.generate_buy_sell_points(df, bis, zhongshu)
    assert isinstance(points, list)
