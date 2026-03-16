"""Chan incremental engine and caching - refactored to use standalone ChanAnalyzer

This module provides incremental update and caching logic for Chan analysis,
refactored from the original to depend on the new ChanAnalyzer instead of
ChanTheoryStrategy.
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import pandas as pd

from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.models import (
    Bi,
    BuySellPoint,
    BuySellPointType,
    ChanConfig,
    Zhongshu,
)


@dataclass
class ChanIncrementalState:
    """Incremental state for Chan structure analysis"""

    fractals: List[Tuple[str, int, float]] = field(default_factory=list)
    bis: List[Bi] = field(default_factory=list)
    zhongshu: List[Zhongshu] = field(default_factory=list)
    signals_cache: List[BuySellPoint] = field(default_factory=list)
    last_processed_idx: int = -1


@dataclass(frozen=True)
class ChanStructureStepCache:
    """Cached step result for a specific index"""

    new_buy_points: Tuple[BuySellPoint, ...]
    new_sell_points: Tuple[BuySellPoint, ...]


@dataclass(frozen=True)
class ChanStructureStateCache:
    """Frozen snapshot of Chan structure state"""

    fractals: Tuple[Tuple[str, int, float], ...]
    bis: Tuple[Bi, ...]
    zhongshu: Tuple[Zhongshu, ...]


class ChanIncrementalEngine:
    """Incremental engine for Chan structure analysis

    Updates state incrementally as new bars are added.
    """

    def __init__(self, analyzer: ChanAnalyzer):
        self.analyzer = analyzer
        self.state = ChanIncrementalState()

    def update(self, df: pd.DataFrame, i: int) -> Dict[str, object]:
        """Update incremental state at index i

        Args:
            df: DataFrame with OHLCV data
            i: Index to update to (must be strictly increasing)

        Returns:
            Dict with new_buy_points, new_sell_points, all_buy_sell_points, state
        """
        if i < 0:
            raise ValueError("Index i must be non-negative")
        if i >= len(df):
            raise ValueError("Index i out of dataframe range")
        if i <= self.state.last_processed_idx:
            raise ValueError("update index must be strictly increasing")

        prev_signal_keys = {
            (point.type.value, point.idx, point.price, point.direction)
            for point in self.state.signals_cache
        }

        current_df = df.iloc[: i + 1].copy()
        self._update_fractal(current_df, i)
        self._update_bi(current_df)
        self._update_zhongshu()
        self._update_signals(current_df)

        delta_signals = []
        for point in self.state.signals_cache:
            key = (point.type.value, point.idx, point.price, point.direction)
            if key not in prev_signal_keys:
                delta_signals.append(point)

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

        new_buy_points = [p for p in delta_signals if p.type in buy_types]
        new_sell_points = [p for p in delta_signals if p.type in sell_types]

        self.state.last_processed_idx = i
        return {
            "new_buy_points": new_buy_points,
            "new_sell_points": new_sell_points,
            "all_buy_sell_points": list(self.state.signals_cache),
            "state": self.state,
        }

    def _update_fractal(self, df: pd.DataFrame, i: int) -> None:
        """Update fractal recognition"""
        _ = i
        self.state.fractals = self.analyzer.recognize_fractal(df)

    def _update_bi(self, df: pd.DataFrame) -> None:
        """Update bi recognition"""
        self.state.bis = self.analyzer.recognize_bi(df, self.state.fractals)

    def _update_zhongshu(self) -> None:
        """Update zhongshu recognition"""
        self.state.zhongshu = self.analyzer.recognize_zhongshu(self.state.bis)

    def _update_signals(self, df: pd.DataFrame) -> None:
        """Update buy/sell point generation"""
        self.state.signals_cache = self.analyzer.generate_buy_sell_points(
            df,
            self.state.bis,
            self.state.zhongshu,
        )


class ChanStructureCache:
    """Caching layer for Chan structure analysis

    Provides incremental computation with caching for efficient
    repeated access to the same indices.
    """

    def __init__(self, analyzer: ChanAnalyzer):
        self._engine = ChanIncrementalEngine(analyzer)
        self._step_cache: Dict[int, ChanStructureStepCache] = {}
        self._max_cached_idx = -1
        self.cache_hits = 0
        self.cache_misses = 0
        self.latest_state: Optional[ChanStructureStateCache] = None

    def get_step(self, df: pd.DataFrame, i: int) -> ChanStructureStepCache:
        """Get cached step result for index i

        Computes incrementally if not cached.
        """
        cached = self._step_cache.get(i)
        if cached is not None:
            self.cache_hits += 1
            return cached

        self.cache_misses += 1
        start_idx = self._max_cached_idx + 1
        for cursor in range(start_idx, i + 1):
            update_result = self._engine.update(df, cursor)
            step = ChanStructureStepCache(
                new_buy_points=tuple(update_result["new_buy_points"]),
                new_sell_points=tuple(update_result["new_sell_points"]),
            )
            self._step_cache[cursor] = step
            self.latest_state = ChanStructureStateCache(
                fractals=tuple(self._engine.state.fractals),
                bis=tuple(self._engine.state.bis),
                zhongshu=tuple(self._engine.state.zhongshu),
            )

        self._max_cached_idx = max(self._max_cached_idx, i)
        return self._step_cache[i]
