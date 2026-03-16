from hummingbot_chan.chan_core.models import (
    Beili,
    BeiliType,
    Bi,
    BuySellPoint,
    BuySellPointType,
    ChanConfig,
    Segment,
    Zhongshu,
    ZhongshuType,
)


def test_beili_type_enum_values():
    assert BeiliType.TOP_DIVERGENCE.value == "top_divergence"
    assert BeiliType.BOTTOM_DIVERGENCE.value == "bottom_divergence"


def test_buy_sell_point_type_enum_values():
    assert BuySellPointType.FIRST_BUY.value == "first_buy"
    assert BuySellPointType.FIRST_SELL.value == "first_sell"
    assert BuySellPointType.SECOND_BUY.value == "second_buy"
    assert BuySellPointType.SECOND_SELL.value == "second_sell"
    assert BuySellPointType.THIRD_BUY.value == "third_buy"
    assert BuySellPointType.THIRD_SELL.value == "third_sell"


def test_zhongshu_type_enum_values():
    assert ZhongshuType.NORMAL.value == "normal"
    assert ZhongshuType.EXTENDED.value == "extended"
    assert ZhongshuType.EXPANDED.value == "expanded"


def test_chan_models_expose_expected_defaults():
    bi = Bi(
        direction="up",
        start_idx=1,
        end_idx=2,
        start_price=1.0,
        end_price=2.0,
        high=2.0,
        low=1.0,
    )
    config = ChanConfig()
    assert bi.direction == "up"
    assert config.min_bars > 0
    assert ZhongshuType.NORMAL.value == "normal"


def test_beili_dataclass():
    beili = Beili(
        type=BeiliType.TOP_DIVERGENCE,
        indicator="macd",
        idx=10,
        price=100.0,
        strength=0.8,
    )
    assert beili.type == BeiliType.TOP_DIVERGENCE
    assert beili.indicator == "macd"
    assert beili.idx == 10
    assert beili.price == 100.0
    assert beili.strength == 0.8


def test_buy_sell_point_dataclass():
    point = BuySellPoint(
        type=BuySellPointType.FIRST_BUY,
        idx=10,
        price=100.0,
        direction="up",
    )
    assert point.type == BuySellPointType.FIRST_BUY
    assert point.idx == 10
    assert point.price == 100.0
    assert point.direction == "up"


def test_zhongshu_dataclass():
    zs = Zhongshu(
        high=100.0,
        low=90.0,
        start_idx=5,
        end_idx=15,
        bi_count=3,
    )
    assert zs.high == 100.0
    assert zs.low == 90.0
    assert zs.bi_count == 3
    assert zs.zs_type == ZhongshuType.NORMAL


def test_segment_dataclass():
    seg = Segment(
        direction="up",
        start_idx=0,
        end_idx=10,
        start_price=90.0,
        end_price=110.0,
        high=115.0,
        low=85.0,
        bi_count=5,
        overlap_high=105.0,
        overlap_low=95.0,
    )
    assert seg.direction == "up"
    assert seg.bi_count == 5
    assert seg.overlap_high > seg.overlap_low


def test_chan_config_defaults():
    config = ChanConfig()
    assert config.macd_fast == 12
    assert config.macd_slow == 26
    assert config.macd_signal == 9
    assert config.lookback == 20
    assert config.min_bars == 5
    assert config.min_bi_for_segment == 3
    assert config.zhongshu_extend_threshold == 9


def test_chan_config_custom_values():
    config = ChanConfig(
        macd_fast=5,
        macd_slow=35,
        macd_signal=5,
        lookback=50,
        min_bars=7,
        min_bi_for_segment=5,
        zhongshu_extend_threshold=12,
    )
    assert config.macd_fast == 5
    assert config.macd_slow == 35
    assert config.lookback == 50
    assert config.min_bars == 7
    assert config.min_bi_for_segment == 5
    assert config.zhongshu_extend_threshold == 12
