"""Chan analyzer - pure structural analysis logic extracted from ChanTheoryStrategy

This module contains the core Chan theory analysis methods without any
BaseStrategy inheritance or execution dependencies.
"""

import logging
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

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


logger = logging.getLogger(__name__)


class ChanAnalyzer:
    """Pure Chan theory analyzer - no execution or strategy dependencies"""

    def __init__(self, config: Optional[ChanConfig] = None):
        self.config = config if config is not None else ChanConfig()

    def calculate_macd(
        self, df: pd.DataFrame
    ) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Calculate MACD indicator values"""
        close = df["close"].values

        ema_fast = pd.Series(close).ewm(span=self.config.macd_fast, adjust=False).mean()
        ema_slow = pd.Series(close).ewm(span=self.config.macd_slow, adjust=False).mean()

        dif = ema_fast - ema_slow
        dea = dif.ewm(span=self.config.macd_signal, adjust=False).mean()
        macd_histogram = (dif - dea) * 2

        return dif.values, dea.values, macd_histogram.values

    def recognize_fractal(self, df: pd.DataFrame) -> List[Tuple[str, int, float]]:
        """识别顶底分型 - 实时友好版本，只使用已完成的K线确认分型

        修复：原来的实现使用 i+1, i+2 的未来数据确认分型，导致回测作弊。
        现在改为检查 i-2 位置是否为分型（使用 i-2, i-1, i 的数据），
        这会导致分型确认延迟 2 根K线，但这是真实的交易延迟。
        """
        if df is None or len(df) < 5:
            return []

        if "high" not in df.columns or "low" not in df.columns:
            return []

        highs = df["high"].values
        lows = df["low"].values
        fractals = []

        # 从索引 2 开始，判断 i-2 是否为分型（使用 i-2, i-1, i 的数据）
        # 这样只使用当前时刻可获得的数据，避免未来函数
        for i in range(2, len(df)):
            check_idx = i - 2  # 检查这个位置是否为分型

            # 顶分型：中间高，两边低
            if (
                highs[check_idx] > highs[check_idx - 1]
                and highs[check_idx] > highs[i - 1]
                and highs[check_idx] > highs[i]
            ):
                fractals.append(("top", check_idx, highs[check_idx]))
            # 底分型：中间低，两边高
            elif (
                lows[check_idx] < lows[check_idx - 1]
                and lows[check_idx] < lows[i - 1]
                and lows[check_idx] < lows[i]
            ):
                fractals.append(("bottom", check_idx, lows[check_idx]))

        return fractals

    def recognize_bi(self, df: pd.DataFrame, fractals: List[Tuple]) -> List[Bi]:
        """识别笔 (Bi) -缠论基本单位"""
        if fractals is None or len(fractals) < 2:
            return []

        filtered_fractals = []
        for f in fractals:
            if not filtered_fractals:
                filtered_fractals.append(f)
            else:
                prev_type, prev_idx, prev_price = filtered_fractals[-1]
                curr_type, curr_idx, curr_price = f

                if curr_type == prev_type:
                    if curr_type == "top":
                        if curr_price > prev_price:
                            filtered_fractals[-1] = f
                    else:
                        if curr_price < prev_price:
                            filtered_fractals[-1] = f
                else:
                    filtered_fractals.append(f)

        bis = []
        for i in range(len(filtered_fractals) - 1):
            f1_type, f1_idx, f1_price = filtered_fractals[i]
            f2_type, f2_idx, f2_price = filtered_fractals[i + 1]

            if f1_type == f2_type:
                continue

            if abs(f2_idx - f1_idx) >= self.config.min_bars:
                direction = "up" if f2_type == "top" else "down"
                bis.append(
                    Bi(
                        direction=direction,
                        start_idx=f1_idx,
                        end_idx=f2_idx,
                        start_price=f1_price,
                        end_price=f2_price,
                        high=max(f1_price, f2_price),
                        low=min(f1_price, f2_price),
                        bi_idx=len(bis),
                    )
                )

        logger.debug(f"识别到 {len(bis)} 笔")
        return bis

    def recognize_zhongshu(self, bis: List[Bi]) -> List[Zhongshu]:
        """识别中枢 (Zhongshu)"""
        if bis is None or len(bis) < 3:
            return []

        zhongshu_list = []
        i = 0

        while i <= len(bis) - 3:
            b1, b2, b3 = bis[i], bis[i + 1], bis[i + 2]
            overlap_high = min(b1.high, b2.high, b3.high)
            overlap_low = max(b1.low, b2.low, b3.low)

            if overlap_high > overlap_low:
                zs_high = overlap_high
                zs_low = overlap_low
                bi_start_idx = i
                bi_end_idx = i + 2

                for j in range(i + 3, len(bis)):
                    next_bi = bis[j]
                    new_overlap_high = min(zs_high, next_bi.high)
                    new_overlap_low = max(zs_low, next_bi.low)

                    if new_overlap_high > new_overlap_low:
                        zs_high = min(zs_high, next_bi.high)
                        zs_low = max(zs_low, next_bi.low)
                        bi_end_idx = j
                    else:
                        break

                bi_count = bi_end_idx - bi_start_idx + 1
                zs_type = (
                    ZhongshuType.EXTENDED
                    if bi_count > self.config.zhongshu_extend_threshold
                    else ZhongshuType.NORMAL
                )

                zhongshu_list.append(
                    Zhongshu(
                        high=zs_high,
                        low=zs_low,
                        start_idx=bis[bi_start_idx].start_idx,
                        end_idx=bis[bi_end_idx].end_idx,
                        bi_count=bi_count,
                        bi_start_idx=bi_start_idx,
                        bi_end_idx=bi_end_idx,
                        zs_type=zs_type,
                    )
                )
                i = bi_end_idx + 1
            else:
                i += 1

        for i in range(len(zhongshu_list) - 1):
            zs1 = zhongshu_list[i]
            zs2 = zhongshu_list[i + 1]
            if zs1.low < zs2.high and zs2.low < zs1.high:
                zs1.zs_type = ZhongshuType.EXPANDED
                zs2.zs_type = ZhongshuType.EXPANDED
                zs2.extended_from = i

        logger.debug(f"识别到 {len(zhongshu_list)} 个中枢")
        return zhongshu_list

    def recognize_segment(self, bis: List[Bi]) -> List[Segment]:
        """识别线段 (Segment) - 由至少3笔组成"""
        if bis is None or len(bis) < 3:
            return []

        segments: List[Segment] = []
        segment_start_idx = 0

        while segment_start_idx <= len(bis) - 3:
            found_segment = False

            for end_idx in range(segment_start_idx + 2, len(bis)):
                current_bis = bis[segment_start_idx : end_idx + 1]

                highs = [b.high for b in current_bis]
                lows = [b.low for b in current_bis]
                overlap_high = min(highs)
                overlap_low = max(lows)

                if overlap_high > overlap_low:
                    found_segment = True

                    if end_idx + 1 < len(bis):
                        next_bi = bis[end_idx + 1]
                        new_highs = highs + [next_bi.high]
                        new_lows = lows + [next_bi.low]
                        new_overlap_high = min(new_highs)
                        new_overlap_low = max(new_lows)

                        if new_overlap_high <= new_overlap_low:
                            segment_bis = bis[segment_start_idx : end_idx + 1]
                            start_price = segment_bis[0].start_price
                            end_price = segment_bis[-1].end_price
                            direction = "up" if end_price > start_price else "down"

                            segments.append(
                                Segment(
                                    direction=direction,
                                    start_idx=segment_bis[0].start_idx,
                                    end_idx=segment_bis[-1].end_idx,
                                    start_price=start_price,
                                    end_price=end_price,
                                    high=max(b.high for b in segment_bis),
                                    low=min(b.low for b in segment_bis),
                                    bi_count=len(segment_bis),
                                    overlap_high=overlap_high,
                                    overlap_low=overlap_low,
                                )
                            )
                            segment_start_idx = end_idx + 1
                            break
                    else:
                        segment_bis = current_bis
                        start_price = segment_bis[0].start_price
                        end_price = segment_bis[-1].end_price
                        direction = "up" if end_price > start_price else "down"

                        segments.append(
                            Segment(
                                direction=direction,
                                start_idx=segment_bis[0].start_idx,
                                end_idx=segment_bis[-1].end_idx,
                                start_price=start_price,
                                end_price=end_price,
                                high=max(b.high for b in segment_bis),
                                low=min(b.low for b in segment_bis),
                                bi_count=len(segment_bis),
                                overlap_high=overlap_high,
                                overlap_low=overlap_low,
                            )
                        )
                        segment_start_idx = end_idx + 1
                        break
                else:
                    if found_segment:
                        segment_bis = bis[segment_start_idx:end_idx]
                        if len(segment_bis) >= 3:
                            prev_highs = [b.high for b in segment_bis]
                            prev_lows = [b.low for b in segment_bis]
                            prev_overlap_high = min(prev_highs)
                            prev_overlap_low = max(prev_lows)

                            if prev_overlap_high > prev_overlap_low:
                                start_price = segment_bis[0].start_price
                                end_price = segment_bis[-1].end_price
                                direction = "up" if end_price > start_price else "down"

                                segments.append(
                                    Segment(
                                        direction=direction,
                                        start_idx=segment_bis[0].start_idx,
                                        end_idx=segment_bis[-1].end_idx,
                                        start_price=start_price,
                                        end_price=end_price,
                                        high=max(b.high for b in segment_bis),
                                        low=min(b.low for b in segment_bis),
                                        bi_count=len(segment_bis),
                                        overlap_high=prev_overlap_high,
                                        overlap_low=prev_overlap_low,
                                    )
                                )
                    segment_start_idx = end_idx
                    break
            else:
                if found_segment:
                    segment_bis = bis[segment_start_idx:]
                    if len(segment_bis) >= 3:
                        highs = [b.high for b in segment_bis]
                        lows = [b.low for b in segment_bis]
                        overlap_high = min(highs)
                        overlap_low = max(lows)

                        if overlap_high > overlap_low:
                            start_price = segment_bis[0].start_price
                            end_price = segment_bis[-1].end_price
                            direction = "up" if end_price > start_price else "down"

                            segments.append(
                                Segment(
                                    direction=direction,
                                    start_idx=segment_bis[0].start_idx,
                                    end_idx=segment_bis[-1].end_idx,
                                    start_price=start_price,
                                    end_price=end_price,
                                    high=max(b.high for b in segment_bis),
                                    low=min(b.low for b in segment_bis),
                                    bi_count=len(segment_bis),
                                    overlap_high=overlap_high,
                                    overlap_low=overlap_low,
                                )
                            )
                break

        logger.debug(f"识别到 {len(segments)} 个线段")
        return segments

    def recognize_beili(self, df: pd.DataFrame, fractals: List[Tuple]) -> List[Beili]:
        """识别背离 (Divergence/Beili)"""
        lookback = self.config.lookback
        if len(df) < lookback or len(fractals) < 4:
            return []

        beili_list = []

        dif, dea, macd_hist = self.calculate_macd(df)
        volume = df["volume"].values
        close = df["close"].values

        for i in range(2, len(fractals) - 1):
            f_type, f_idx, f_price = fractals[i]
            prev_f_type, prev_f_idx, prev_f_price = fractals[i - 2]

            if f_type != prev_f_type:
                continue

            lookback_start = max(0, f_idx - lookback)

            if f_type == "top":
                if f_price > prev_f_price:
                    macd_high_in_range = np.max(macd_hist[lookback_start : f_idx + 1])
                    prev_macd_high = macd_hist[prev_f_idx]

                    if macd_high_in_range < prev_macd_high:
                        price_diff = (
                            (f_price - prev_f_price) / prev_f_price
                            if prev_f_price != 0
                            else 0.0
                        )
                        prev_macd_abs = abs(prev_macd_high)
                        macd_diff = (
                            (prev_macd_high - macd_high_in_range) / prev_macd_abs
                            if prev_macd_abs != 0
                            else 0.0
                        )
                        strength = min(1.0, (price_diff + macd_diff) / 2)

                        beili_list.append(
                            Beili(
                                type=BeiliType.TOP_DIVERGENCE,
                                indicator="macd",
                                idx=f_idx,
                                price=f_price,
                                strength=strength,
                            )
                        )

                    if f_idx < len(volume) and prev_f_idx < len(volume):
                        vol_high = np.max(volume[lookback_start : f_idx + 1])
                        prev_vol_high = volume[prev_f_idx]

                        if vol_high < prev_vol_high:
                            price_diff = (
                                (f_price - prev_f_price) / prev_f_price
                                if prev_f_price != 0
                                else 0.0
                            )
                            vol_diff = (
                                (prev_vol_high - vol_high) / prev_vol_high
                                if prev_vol_high != 0
                                else 0.0
                            )
                            strength = min(1.0, (price_diff + vol_diff) / 2)

                            beili_list.append(
                                Beili(
                                    type=BeiliType.TOP_DIVERGENCE,
                                    indicator="volume",
                                    idx=f_idx,
                                    price=f_price,
                                    strength=strength,
                                )
                            )

            elif f_type == "bottom":
                if f_price < prev_f_price:
                    macd_low_in_range = np.min(macd_hist[lookback_start : f_idx + 1])
                    prev_macd_low = macd_hist[prev_f_idx]

                    if macd_low_in_range > prev_macd_low:
                        price_diff = (
                            (prev_f_price - f_price) / prev_f_price
                            if prev_f_price != 0
                            else 0.0
                        )
                        prev_macd_abs = abs(prev_macd_low)
                        macd_diff = (
                            (macd_low_in_range - prev_macd_low) / prev_macd_abs
                            if prev_macd_abs != 0
                            else 0.0
                        )
                        strength = min(1.0, (price_diff + macd_diff) / 2)

                        beili_list.append(
                            Beili(
                                type=BeiliType.BOTTOM_DIVERGENCE,
                                indicator="macd",
                                idx=f_idx,
                                price=f_price,
                                strength=strength,
                            )
                        )

                    if f_idx < len(volume) and prev_f_idx < len(volume):
                        vol_low = np.min(volume[lookback_start : f_idx + 1])
                        prev_vol_low = volume[prev_f_idx]

                        if vol_low < prev_vol_low:
                            price_diff = (
                                (prev_f_price - f_price) / prev_f_price
                                if prev_f_price != 0
                                else 0.0
                            )
                            vol_diff = (
                                (prev_vol_low - vol_low) / prev_vol_low
                                if prev_vol_low != 0
                                else 0.0
                            )
                            strength = min(1.0, (price_diff + vol_diff) / 2)

                            beili_list.append(
                                Beili(
                                    type=BeiliType.BOTTOM_DIVERGENCE,
                                    indicator="volume",
                                    idx=f_idx,
                                    price=f_price,
                                    strength=strength,
                                )
                            )

        return beili_list

    def generate_buy_sell_points(
        self,
        df: pd.DataFrame,
        bis: List[Bi],
        zhongshu_list: List[Zhongshu],
    ) -> List[BuySellPoint]:
        """生成买卖点"""
        if df is None or len(df) < 5:
            return []
        if bis is None or len(bis) < 3:
            return []
        if zhongshu_list is None or len(zhongshu_list) < 1:
            return []

        buy_sell_points = []

        fractals = self.recognize_fractal(df)
        beili_list = self.recognize_beili(df, fractals)

        first_buy_points = []
        first_sell_points = []

        for zs in zhongshu_list:
            zs_high = zs.high
            zs_low = zs.low
            zs_bi_start = zs.bi_start_idx
            zs_bi_end = zs.bi_end_idx

            for bi_idx in range(zs_bi_end + 1, len(bis)):
                bi = bis[bi_idx]

                if bi.direction == "down" and bi.low < zs_low:
                    for beili in beili_list:
                        if (
                            beili.type == BeiliType.BOTTOM_DIVERGENCE
                            and bi.start_idx <= beili.idx <= bi.end_idx
                        ):
                            if bi_idx + 1 < len(bis):
                                next_bi = bis[bi_idx + 1]
                                if next_bi.direction == "up":
                                    buy_point = BuySellPoint(
                                        type=BuySellPointType.FIRST_BUY,
                                        idx=next_bi.start_idx,
                                        price=next_bi.start_price,
                                        direction="up",
                                        related_zhongshu=zs,
                                    )
                                    buy_sell_points.append(buy_point)
                                    first_buy_points.append(
                                        (bi_idx + 1, next_bi.start_price, zs)
                                    )
                            break

                if bi.direction == "up" and bi.high > zs_high:
                    for beili in beili_list:
                        if (
                            beili.type == BeiliType.TOP_DIVERGENCE
                            and bi.start_idx <= beili.idx <= bi.end_idx
                        ):
                            if bi_idx + 1 < len(bis):
                                next_bi = bis[bi_idx + 1]
                                if next_bi.direction == "down":
                                    sell_point = BuySellPoint(
                                        type=BuySellPointType.FIRST_SELL,
                                        idx=next_bi.start_idx,
                                        price=next_bi.start_price,
                                        direction="down",
                                        related_zhongshu=zs,
                                    )
                                    buy_sell_points.append(sell_point)
                                    first_sell_points.append(
                                        (bi_idx + 1, next_bi.start_price, zs)
                                    )
                            break

        for fb_idx, fb_price, fb_zs in first_buy_points:
            for bi_idx in range(fb_idx + 1, len(bis)):
                bi = bis[bi_idx]
                if bi.direction == "down":
                    if bi.low > fb_price:
                        if bi_idx + 1 < len(bis):
                            next_bi = bis[bi_idx + 1]
                            if next_bi.direction == "up":
                                buy_point = BuySellPoint(
                                    type=BuySellPointType.SECOND_BUY,
                                    idx=bi.end_idx,
                                    price=bi.end_price,
                                    direction="up",
                                    related_zhongshu=fb_zs,
                                )
                                buy_sell_points.append(buy_point)
                    break

        for fs_idx, fs_price, fs_zs in first_sell_points:
            for bi_idx in range(fs_idx + 1, len(bis)):
                bi = bis[bi_idx]
                if bi.direction == "up":
                    if bi.high < fs_price:
                        if bi_idx + 1 < len(bis):
                            next_bi = bis[bi_idx + 1]
                            if next_bi.direction == "down":
                                sell_point = BuySellPoint(
                                    type=BuySellPointType.SECOND_SELL,
                                    idx=bi.end_idx,
                                    price=bi.end_price,
                                    direction="down",
                                    related_zhongshu=fs_zs,
                                )
                                buy_sell_points.append(sell_point)
                    break

        for zs in zhongshu_list:
            zs_high = zs.high
            zs_low = zs.low
            zs_bi_end = zs.bi_end_idx

            for bi_idx in range(zs_bi_end + 1, len(bis)):
                bi = bis[bi_idx]

                if bi.direction == "up" and bi.high > zs_high:
                    for next_bi_idx in range(bi_idx + 1, len(bis)):
                        next_bi = bis[next_bi_idx]
                        if next_bi.direction == "down":
                            if next_bi.low > zs_high:
                                if next_bi_idx + 1 < len(bis):
                                    confirm_bi = bis[next_bi_idx + 1]
                                    if confirm_bi.direction == "up":
                                        buy_point = BuySellPoint(
                                            type=BuySellPointType.THIRD_BUY,
                                            idx=next_bi.end_idx,
                                            price=next_bi.end_price,
                                            direction="up",
                                            related_zhongshu=zs,
                                        )
                                        buy_sell_points.append(buy_point)
                            break

                if bi.direction == "down" and bi.low < zs_low:
                    for next_bi_idx in range(bi_idx + 1, len(bis)):
                        next_bi = bis[next_bi_idx]
                        if next_bi.direction == "up":
                            if next_bi.high < zs_low:
                                if next_bi_idx + 1 < len(bis):
                                    confirm_bi = bis[next_bi_idx + 1]
                                    if confirm_bi.direction == "down":
                                        sell_point = BuySellPoint(
                                            type=BuySellPointType.THIRD_SELL,
                                            idx=next_bi.end_idx,
                                            price=next_bi.end_price,
                                            direction="down",
                                            related_zhongshu=zs,
                                        )
                                        buy_sell_points.append(sell_point)
                            break

        buy_sell_points.sort(key=lambda x: x.idx)

        # 去重：同一位置只保留一个买卖点（优先级：一类 > 二类 > 三类）
        seen_indices = {}
        unique_points = []
        type_priority = {
            BuySellPointType.FIRST_BUY: 1,
            BuySellPointType.FIRST_SELL: 1,
            BuySellPointType.SECOND_BUY: 2,
            BuySellPointType.SECOND_SELL: 2,
            BuySellPointType.THIRD_BUY: 3,
            BuySellPointType.THIRD_SELL: 3,
        }

        for point in buy_sell_points:
            idx = point.idx
            if idx not in seen_indices:
                seen_indices[idx] = point
                unique_points.append(point)
            else:
                # 比较优先级，保留优先级高的
                existing = seen_indices[idx]
                if type_priority[point.type] < type_priority[existing.type]:
                    unique_points.remove(existing)
                    seen_indices[idx] = point
                    unique_points.append(point)

        return sorted(unique_points, key=lambda x: x.idx)
