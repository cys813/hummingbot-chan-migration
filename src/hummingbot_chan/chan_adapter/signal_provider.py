"""Internal Chan signal provider for the migration repo"""

from datetime import datetime
from typing import Optional

import pandas as pd

from hummingbot_chan.chan_adapter.mapper import map_buy_sell_points_to_signal
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.models import (
    Bi,
    BuySellPoint,
    BuySellPointType,
    ChanConfig,
    Zhongshu,
)
from hummingbot_chan.signal_engine.base import Signal, SignalPayload


class ChanSignalProvider:
    """Internal Chan signal provider that produces signals from dataframe input

    This provider bridges the migrated Chan core analysis to the existing
    migration repo's signal infrastructure without depending on the original
    strategy runtime.

    Signal policy order (mirroring original strategy):
    1. Buy/sell points with price buffer gating
    2. Zhongshu breakout fallback
    3. Final bi-direction fallback
    """

    def __init__(
        self,
        config: Optional[ChanConfig] = None,
        symbol: str = "UNKNOWN",
        min_bars: int = 50,
    ):
        self.config = config if config is not None else ChanConfig()
        self.analyzer = ChanAnalyzer(self.config)
        self.symbol = symbol
        self.min_bars = min_bars

    def get_signal_from_df(self, df: pd.DataFrame) -> Optional[SignalPayload]:
        """Get signal from DataFrame input

        Args:
            df: OHLCV DataFrame with columns: close, high, low, volume

        Returns:
            SignalPayload if actionable signal, None otherwise
        """
        if df is None or len(df) < self.min_bars:
            return None

        if not all(col in df.columns for col in ["close", "high", "low", "volume"]):
            return None

        current_idx = len(df) - 1
        current_price = df["close"].iloc[-1]

        fractals = self.analyzer.recognize_fractal(df)
        bis = self.analyzer.recognize_bi(df, fractals)

        if len(bis) < 3:
            return None

        zhongshu = self.analyzer.recognize_zhongshu(bis)
        beili_list = self.analyzer.recognize_beili(df, fractals)
        buy_sell_points = self.analyzer.generate_buy_sell_points(df, bis, zhongshu)

        signal = self._compute_signal(
            df=df,
            bis=bis,
            zhongshu=zhongshu,
            beili_list=beili_list,
            buy_sell_points=buy_sell_points,
            current_idx=current_idx,
            current_price=current_price,
        )

        if signal is None:
            return None

        reason = self._generate_reason(
            buy_sell_points, bis, zhongshu, signal, current_idx
        )

        return SignalPayload(
            symbol=self.symbol,
            timestamp=datetime.now(),
            signal=signal,
            reason=reason,
        )

    def _compute_signal(
        self,
        df: pd.DataFrame,
        bis: list,
        zhongshu: list,
        beili_list: list,
        buy_sell_points: list,
        current_idx: int,
        current_price: float,
    ) -> Optional[Signal]:
        """Compute signal using the full policy hierarchy.

        This mirrors the original strategy's signal generation logic:
        1. Check recent buy/sell points with price buffer gating
        2. Check zhongshu breakout fallback
        3. Fall back to latest bi direction
        """
        all_points = buy_sell_points if buy_sell_points else []

        recent_buy_points = [
            bp
            for bp in all_points
            if bp.type in (BuySellPointType.FIRST_BUY, BuySellPointType.SECOND_BUY)
            and bp.idx <= current_idx
            and bp.idx >= current_idx - 20
        ]
        for bp in recent_buy_points:
            buffer = bp.price * 0.001
            if current_price > bp.price + buffer:
                return Signal.LONG

        recent_sell_points = [
            sp
            for sp in all_points
            if sp.type in (BuySellPointType.FIRST_SELL, BuySellPointType.SECOND_SELL)
            and sp.idx <= current_idx
            and sp.idx >= current_idx - 20
        ]
        for sp in recent_sell_points:
            buffer = sp.price * 0.001
            if current_price < sp.price - buffer:
                return Signal.SHORT

        if zhongshu:
            latest_zs = zhongshu[-1]
            if current_price > latest_zs.high * 1.001:
                return Signal.LONG
            elif current_price < latest_zs.low * 0.999:
                return Signal.SHORT

        if bis:
            latest_bi = bis[-1]
            if latest_bi.direction == "up":
                return Signal.LONG
            else:
                return Signal.SHORT

        return None

    def _generate_reason(
        self,
        buy_sell_points: list,
        bis: list,
        zhongshu: list,
        signal: Signal,
        current_idx: int,
    ) -> str:
        """Generate human-readable reason for the signal"""
        recent_points = [p for p in buy_sell_points if current_idx - p.idx <= 20]

        if signal == Signal.LONG:
            if recent_points:
                buy_points = [p for p in recent_points if "buy" in p.type.value]
                if buy_points:
                    return f"Buy signal from {buy_points[0].type.value}"
            if zhongshu:
                latest_zs = zhongshu[-1]
                current_price = None
                if latest_zs:
                    return "Buy signal from zhongshu breakout"
            if bis:
                return "Buy signal from bi direction"
            return "Buy signal"

        if signal == Signal.SHORT:
            if recent_points:
                sell_points = [p for p in recent_points if "sell" in p.type.value]
                if sell_points:
                    return f"Sell signal from {sell_points[0].type.value}"
            if zhongshu:
                return "Sell signal from zhongshu breakout"
            if bis:
                return "Sell signal from bi direction"
            return "Sell signal"

        return "Hold signal"
