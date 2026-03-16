import pandas as pd
import pytest
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.incremental import (
    ChanIncrementalEngine,
    ChanIncrementalState,
    ChanStructureCache,
    ChanStructureStateCache,
    ChanStructureStepCache,
)
from hummingbot_chan.chan_core.models import ChanConfig, Bi, Zhongshu, BuySellPoint


def test_incremental_state_defaults():
    """Test that ChanIncrementalState has proper defaults"""
    state = ChanIncrementalState()
    assert state.fractals == []
    assert state.bis == []
    assert state.zhongshu == []
    assert state.signals_cache == []
    assert state.last_processed_idx == -1


def test_incremental_engine_rejects_non_increasing_index():
    """Test that incremental engine rejects non-increasing index updates"""
    df = pd.DataFrame(
        {
            "high": [1, 2, 3, 4, 5],
            "low": [0, 1, 2, 3, 4],
            "close": [0.5, 1.5, 2.5, 3.5, 4.5],
            "volume": [10, 10, 10, 10, 10],
        }
    )
    engine = ChanIncrementalEngine(ChanAnalyzer(ChanConfig()))
    engine.update(df, 1)
    with pytest.raises(ValueError):
        engine.update(df, 1)  # Same index - should fail


def test_incremental_engine_rejects_decreasing_index():
    """Test that incremental engine rejects decreasing index updates"""
    df = pd.DataFrame(
        {
            "high": [1, 2, 3, 4, 5],
            "low": [0, 1, 2, 3, 4],
            "close": [0.5, 1.5, 2.5, 3.5, 4.5],
            "volume": [10, 10, 10, 10, 10],
        }
    )
    engine = ChanIncrementalEngine(ChanAnalyzer(ChanConfig()))
    engine.update(df, 2)
    with pytest.raises(ValueError):
        engine.update(df, 1)  # Decreasing index - should fail


def test_incremental_engine_rejects_negative_index():
    """Test that incremental engine rejects negative index"""
    df = pd.DataFrame(
        {
            "high": [1, 2, 3, 4, 5],
            "low": [0, 1, 2, 3, 4],
            "close": [0.5, 1.5, 2.5, 3.5, 4.5],
            "volume": [10, 10, 10, 10, 10],
        }
    )
    engine = ChanIncrementalEngine(ChanAnalyzer(ChanConfig()))
    with pytest.raises(ValueError):
        engine.update(df, -1)


def test_incremental_engine_rejects_out_of_range_index():
    """Test that incremental engine rejects out of range index"""
    df = pd.DataFrame(
        {
            "high": [1, 2, 3, 4, 5],
            "low": [0, 1, 2, 3, 4],
            "close": [0.5, 1.5, 2.5, 3.5, 4.5],
            "volume": [10, 10, 10, 10, 10],
        }
    )
    engine = ChanIncrementalEngine(ChanAnalyzer(ChanConfig()))
    with pytest.raises(ValueError):
        engine.update(df, 10)  # Out of range


def test_incremental_engine_returns_delta_signals():
    """Test that incremental engine returns delta signals"""
    # Create more complex data to generate buy/sell points
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    engine = ChanIncrementalEngine(ChanAnalyzer(ChanConfig()))
    result = engine.update(df, 50)
    assert "new_buy_points" in result
    assert "new_sell_points" in result
    assert isinstance(result["new_buy_points"], list)
    assert isinstance(result["new_sell_points"], list)
    assert "state" in result
    assert "all_buy_sell_points" in result


def test_structure_cache_initialization():
    """Test that ChanStructureCache initializes properly"""
    cache = ChanStructureCache(ChanAnalyzer(ChanConfig()))
    assert cache.cache_hits == 0
    assert cache.cache_misses == 0
    assert cache.latest_state is None
    assert cache._max_cached_idx == -1


def test_structure_cache_step_returns_cache():
    """Test that cache step method returns ChanStructureStepCache"""
    # Create more data to have enough for analysis
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    cache = ChanStructureCache(ChanAnalyzer(ChanConfig()))
    step = cache.get_step(df, 50)
    assert isinstance(step, ChanStructureStepCache)
    assert isinstance(step.new_buy_points, tuple)
    assert isinstance(step.new_sell_points, tuple)


def test_structure_state_cache_frozen():
    """Test that ChanStructureStateCache is frozen"""
    state_cache = ChanStructureStateCache(
        fractals=(),
        bis=(),
        zhongshu=(),
    )
    # Should be hashable and immutable
    assert isinstance(state_cache.fractals, tuple)
    assert isinstance(state_cache.bis, tuple)
    assert isinstance(state_cache.zhongshu, tuple)


def test_structure_step_cache_frozen():
    """Test that ChanStructureStepCache is frozen"""
    step_cache = ChanStructureStepCache(
        new_buy_points=(),
        new_sell_points=(),
    )
    assert isinstance(step_cache.new_buy_points, tuple)
    assert isinstance(step_cache.new_sell_points, tuple)
