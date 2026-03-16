"""Internal Chan signal provider for the migration repo"""

from datetime import datetime
from typing import Optional

import pandas as pd

from hummingbot_chan.chan_adapter.mapper import map_buy_sell_points_to_signal
from hummingbot_chan.chan_core.analyzer import ChanAnalyzer
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.signal_engine.base import Signal, SignalPayload


class ChanSignalProvider:
    """Internal Chan signal provider that produces signals from dataframe input

    This provider bridges the migrated Chan core analysis to the existing
    migration repo's signal infrastructure without depending on the original
    strategy runtime.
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
        buy_sell_points = self.analyzer.generate_buy_sell_points(df, bis, zhongshu)

        signal = map_buy_sell_points_to_signal(
            buy_sell_points,
            current_idx=current_idx,
            current_price=current_price,
            lookback=20,
        )

        if signal is None:
            return None

        reason = self._generate_reason(buy_sell_points, current_idx, signal)

        return SignalPayload(
            symbol=self.symbol,
            timestamp=datetime.now(),
            signal=signal,
            reason=reason,
        )

    def _generate_reason(
        self,
        buy_sell_points: list,
        current_idx: int,
        signal: Signal,
    ) -> str:
        """Generate human-readable reason for the signal"""
        recent_points = [p for p in buy_sell_points if current_idx - p.idx <= 20]

        if not recent_points:
            return "No recent buy/sell points"

        if signal == Signal.LONG:
            buy_points = [p for p in recent_points if "buy" in p.type.value]
            if buy_points:
                return f"Buy signal from {buy_points[0].type.value}"
            return "Buy signal from Chan analysis"

        if signal == Signal.SHORT:
            sell_points = [p for p in recent_points if "sell" in p.type.value]
            if sell_points:
                return f"Sell signal from {sell_points[0].type.value}"
            return "Sell signal from Chan analysis"

        return "Hold signal"
