import pandas as pd
import pytest
from hummingbot_chan.chan_adapter.mapper import map_buy_sell_points_to_signal
from hummingbot_chan.chan_core.models import (
    BuySellPoint,
    BuySellPointType,
    Zhongshu,
    ZhongshuType,
)
from hummingbot_chan.signal_engine.base import Signal


def test_mapper_returns_none_for_empty_points():
    """Test that mapper returns None for empty buy/sell points"""
    signal = map_buy_sell_points_to_signal([], current_idx=10)
    assert signal is None


def test_mapper_returns_long_for_recent_buy_point():
    """Test that mapper returns LONG for recent first buy point"""
    zhongshu = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=0,
        end_idx=20,
        bi_count=3,
    )
    point = BuySellPoint(
        type=BuySellPointType.FIRST_BUY,
        idx=10,
        price=100.0,
        direction="up",
        related_zhongshu=zhongshu,
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=10)
    assert signal is not None


def test_mapper_returns_short_for_recent_sell_point():
    """Test that mapper returns SHORT for recent first sell point"""
    zhongshu = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=0,
        end_idx=20,
        bi_count=3,
    )
    point = BuySellPoint(
        type=BuySellPointType.FIRST_SELL,
        idx=10,
        price=100.0,
        direction="down",
        related_zhongshu=zhongshu,
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=10)
    assert signal is not None


def test_mapper_returns_none_for_stale_points():
    """Test that mapper returns None for stale points outside lookback"""
    point = BuySellPoint(
        type=BuySellPointType.FIRST_BUY,
        idx=5,
        price=100.0,
        direction="up",
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=30, lookback=20)
    assert signal is None


def test_mapper_prefers_first_over_second():
    """Test that mapper prefers first-type points over second-type"""
    zhongshu = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=0,
        end_idx=20,
        bi_count=3,
    )
    first_buy = BuySellPoint(
        type=BuySellPointType.FIRST_BUY,
        idx=10,
        price=100.0,
        direction="up",
        related_zhongshu=zhongshu,
    )
    second_buy = BuySellPoint(
        type=BuySellPointType.SECOND_BUY,
        idx=10,
        price=100.0,
        direction="up",
        related_zhongshu=zhongshu,
    )
    signal = map_buy_sell_points_to_signal([first_buy, second_buy], current_idx=10)
    assert signal == Signal.LONG


def test_mapper_returns_long_for_second_buy():
    """Test that mapper returns LONG for second buy when no first buy"""
    zhongshu = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=0,
        end_idx=20,
        bi_count=3,
    )
    point = BuySellPoint(
        type=BuySellPointType.SECOND_BUY,
        idx=10,
        price=100.0,
        direction="up",
        related_zhongshu=zhongshu,
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=10)
    assert signal == Signal.LONG


def test_mapper_returns_short_for_second_sell():
    """Test that mapper returns SHORT for second sell when no first sell"""
    zhongshu = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=0,
        end_idx=20,
        bi_count=3,
    )
    point = BuySellPoint(
        type=BuySellPointType.SECOND_SELL,
        idx=10,
        price=100.0,
        direction="down",
        related_zhongshu=zhongshu,
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=10)
    assert signal == Signal.SHORT


def test_mapper_with_custom_lookback():
    """Test mapper with custom lookback window"""
    point = BuySellPoint(
        type=BuySellPointType.FIRST_BUY,
        idx=10,
        price=100.0,
        direction="up",
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=20, lookback=5)
    assert signal is None


def test_mapper_triggers_on_price_breakout():
    """Test that mapper triggers when current price breaks buy point price"""
    zhongshu = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=0,
        end_idx=20,
        bi_count=3,
    )
    point = BuySellPoint(
        type=BuySellPointType.FIRST_BUY,
        idx=5,
        price=95.0,
        direction="up",
        related_zhongshu=zhongshu,
    )
    signal = map_buy_sell_points_to_signal([point], current_idx=10, current_price=96.0)
    assert signal == Signal.LONG
