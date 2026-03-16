"""Chan core domain models - migrated from crypto-quant-system strategy/chan_theory.py"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, Tuple


class BeiliType(Enum):
    """背离类型 (Divergence types)"""

    TOP_DIVERGENCE = "top_divergence"  # 顶背离（价格新高，指标没新高）
    BOTTOM_DIVERGENCE = "bottom_divergence"  # 底背离（价格新低，指标没新低）


class BuySellPointType(Enum):
    """买卖点类型 (Buy/Sell point types)"""

    FIRST_BUY = "first_buy"  # 一类买点
    FIRST_SELL = "first_sell"  # 一类卖点
    SECOND_BUY = "second_buy"  # 二类买点
    SECOND_SELL = "second_sell"  # 二类卖点
    THIRD_BUY = "third_buy"  # 三类买点
    THIRD_SELL = "third_sell"  # 三类卖点


class ZhongshuType(Enum):
    """中枢类型 (Center/Zone types)"""

    NORMAL = "normal"  # 普通中枢
    EXTENDED = "extended"  # 延伸中枢（超过9笔）
    EXPANDED = "expanded"  # 扩展中枢（两个中枢重叠）


@dataclass
class Beili:
    """背离信号 (Divergence signal)"""

    type: BeiliType
    indicator: str  # 'macd' 或 'volume'
    idx: int  # 背离发生的K线索引
    price: float  # 背离时的价格
    strength: float  # 背离强度 (0-1)


@dataclass
class BuySellPoint:
    """买卖点 (Buy/Sell point)"""

    type: BuySellPointType
    idx: int  # K线索引
    price: float  # 价格
    direction: str  # 'up' 或 'down'
    related_zhongshu: Optional["Zhongshu"] = None  # 关联的中枢


@dataclass
class Zhongshu:
    """中枢 (Center/Zone)"""

    high: float  # 上沿
    low: float  # 下沿
    start_idx: int  # 起始K线索引
    end_idx: int  # 结束K线索引
    bi_count: int  # 包含的笔数
    zs_type: ZhongshuType = ZhongshuType.NORMAL
    extended_from: Optional[int] = None  # 延伸来源中枢索引
    bi_start_idx: int = 0  # 起始笔索引
    bi_end_idx: int = 0  # 结束笔索引


@dataclass
class Bi:
    """笔 - 缠论基本单位 (Bi - Chan theory basic unit)"""

    direction: str  # 'up' 或 'down'
    start_idx: int  # 起始K线索引
    end_idx: int  # 结束K线索引
    start_price: float  # 起始价格
    end_price: float  # 结束价格
    high: float  # 笔的最高价
    low: float  # 笔的最低价
    bi_idx: int = 0  # 笔的索引（在笔列表中的位置）


@dataclass
class Segment:
    """线段 - 由至少3笔组成 (Segment - composed of at least 3 bis)"""

    direction: str  # 'up' 或 'down'
    start_idx: int  # 起始K线索引
    end_idx: int  # 结束K线索引
    start_price: float  # 起始价格
    end_price: float  # 结束价格
    high: float  # 线段最高价
    low: float  # 线段最低价
    bi_count: int  # 包含的笔数
    overlap_high: float  # 重叠区域上沿
    overlap_low: float  # 重叠区域下沿


@dataclass
class ChanConfig:
    """缠论策略配置 (Chan theory strategy configuration)"""

    # MACD 参数
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9

    # 回溯周期
    lookback: int = 20

    # 最小 K 线数（形成一笔的最少K线数）
    min_bars: int = 5

    # 线段最小笔数
    min_bi_for_segment: int = 3

    # 中枢延伸阈值（超过此笔数则为延伸中枢）
    zhongshu_extend_threshold: int = 9
