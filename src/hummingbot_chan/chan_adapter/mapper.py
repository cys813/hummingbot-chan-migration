"""Mapper to convert Chan buy/sell points into normalized signal actions"""

from typing import List, Optional

from hummingbot_chan.chan_core.models import BuySellPoint, BuySellPointType
from hummingbot_chan.signal_engine.base import Signal


def map_buy_sell_points_to_signal(
    buy_sell_points: List[BuySellPoint],
    current_idx: int,
    current_price: Optional[float] = None,
    lookback: int = 20,
) -> Optional[Signal]:
    """Map Chan buy/sell points to normalized signal

    Args:
        buy_sell_points: List of Chan buy/sell points
        current_idx: Current bar index
        current_price: Current price (optional, for breakout detection)
        lookback: Number of bars to consider for recency

    Returns:
        Signal.LONG for buy points, Signal.SHORT for sell points,
        or None if no actionable signal
    """
    if not buy_sell_points:
        return None

    buy_types = {
        BuySellPointType.FIRST_BUY,
        BuySellPointType.SECOND_BUY,
        BuySellPointType.THIRD_BUY,
    }
    sell_types = {
        BuySellPointType.FIRST_SELL,
        BuySellPointType.SECOND_SELL,
        BuySellPointType.THIRD_SELL,
    }

    recent_buy_points = []
    recent_sell_points = []

    for point in buy_sell_points:
        if current_idx - point.idx > lookback:
            continue

        if point.type in buy_types:
            recent_buy_points.append(point)
        elif point.type in sell_types:
            recent_sell_points.append(point)

    if not recent_buy_points and not recent_sell_points:
        return None

    buy_priority = {
        BuySellPointType.FIRST_BUY: 1,
        BuySellPointType.SECOND_BUY: 2,
        BuySellPointType.THIRD_BUY: 3,
    }
    sell_priority = {
        BuySellPointType.FIRST_SELL: 1,
        BuySellPointType.SECOND_SELL: 2,
        BuySellPointType.THIRD_SELL: 3,
    }

    best_buy = min(recent_buy_points, key=lambda p: buy_priority[p.type], default=None)
    best_sell = min(
        recent_sell_points, key=lambda p: sell_priority[p.type], default=None
    )

    if best_buy is None:
        return Signal.SHORT

    if best_sell is None:
        return Signal.LONG

    if buy_priority[best_buy.type] <= sell_priority[best_sell.type]:
        if current_price is not None:
            if current_price > best_buy.price * 1.001:
                return Signal.LONG
            return None
        return Signal.LONG

    if current_price is not None:
        if current_price < best_sell.price * 0.999:
            return Signal.SHORT
        return None

    return Signal.SHORT
