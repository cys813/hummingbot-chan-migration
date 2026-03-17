"""Hummingbot-native Chan strategy wrapper

PRIMARY PATH: DataFrame-first evaluation via evaluate_df()
This is the canonical entrypoint for native runtime/backtest integration.

Usage:
    from hummingbot_chan.hb_integration.native_strategy import NativeChanStrategy
    import pandas as pd

    df = pd.DataFrame({
        "close": [100, 101, 102, ...],
        "high": [101, 102, 103, ...],
        "low": [99, 100, 101, ...],
        "volume": [1000, 1000, 1000, ...],
    })
    strategy = NativeChanStrategy(symbol="BTC-USDT", min_bars=50)
    result = strategy.evaluate_df(df)  # PRIMARY ENTRYPOINT

Note: This is the PRIMARY integration path. The older signal_strategy.py
and backtest_adapter.py remain as secondary/transitional helpers.
"""

from dataclasses import dataclass
from typing import Any, Dict, Optional

import pandas as pd

from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.signal_engine.base import Signal


@dataclass
class NativeSignalAction:
    """Signal action output for Hummingbot-native consumption."""

    action: str
    signal: Optional[Signal]
    reason: str
    price: float
    timestamp: int


class NativeChanStrategy:
    """Hummingbot-native strategy wrapper for Chan signals.

    This is the PRIMARY integration path to Hummingbot's native
    backtest/execution engine. It translates market data into
    Chan signal decisions and returns actionable directives
    for the Hummingbot host.
    """

    def __init__(
        self,
        symbol: str,
        config: Optional[ChanConfig] = None,
        min_bars: int = 50,
    ):
        self.symbol = symbol
        self.config = config if config is not None else ChanConfig()
        self.min_bars = min_bars
        self.provider = ChanSignalProvider(
            config=self.config,
            symbol=symbol,
            min_bars=min_bars,
        )

    def on_tick(self, market_data: Dict[str, Any]) -> Optional[NativeSignalAction]:
        """Process a single tick/bar from Hummingbot-native host.

        Args:
            market_data: Dict with at least 'close', 'high', 'low', 'volume'

        Returns:
            NativeSignalAction if actionable, None otherwise
        """
        df = self._extract_dataframe(market_data)
        if df is None:
            return None

        payload = self.provider.get_signal_from_df(df)

        if payload is None:
            return None

        action = self._signal_to_action(payload.signal)

        return NativeSignalAction(
            action=action,
            signal=payload.signal,
            reason=payload.reason,
            price=df["close"].iloc[-1],
            timestamp=int(pd.Timestamp.now().timestamp() * 1000),
        )

    def on_candle(self, candle_data: Dict[str, Any]) -> Optional[NativeSignalAction]:
        """Process a candle from Hummingbot-native host (alias for on_tick).

        Args:
            candle_data: Dict with at least 'close', 'high', 'low', 'volume'

        Returns:
            NativeSignalAction if actionable, None otherwise
        """
        return self.on_tick(candle_data)

    def _extract_dataframe(self, market_data: Dict[str, Any]) -> Optional[pd.DataFrame]:
        """Extract DataFrame from market data dict.

        Args:
            market_data: Market data dict

        Returns:
            DataFrame with OHLCV columns or None if insufficient data
        """
        if market_data is None:
            return None

        if "close" not in market_data:
            return None

        if isinstance(market_data.get("close"), (list, pd.Series)):
            return pd.DataFrame(market_data)

        return pd.DataFrame({k: [v] for k, v in market_data.items()})

    def _signal_to_action(self, signal: Signal) -> str:
        """Convert Signal enum to action string.

        Args:
            signal: Signal enum

        Returns:
            Action string for Hummingbot
        """
        if signal == Signal.LONG:
            return "BUY"
        elif signal == Signal.SHORT:
            return "SELL"
        else:
            return "HOLD"

    def evaluate_df(self, df: pd.DataFrame) -> Optional[NativeSignalAction]:
        """Evaluate a DataFrame directly (PRIMARY evaluation path).

        This is the canonical DataFrame-first entrypoint for native runtime
        and backtest integration. Use this method as the primary way to
        evaluate market data and generate Chan signals.

        Args:
            df: OHLCV DataFrame with at least close, high, low, volume columns

        Returns:
            NativeSignalAction if actionable, None otherwise
        """
        if df is None or len(df) < self.min_bars:
            return None

        payload = self.provider.get_signal_from_df(df)

        if payload is None:
            return None

        action = self._signal_to_action(payload.signal)

        return NativeSignalAction(
            action=action,
            signal=payload.signal,
            reason=payload.reason,
            price=df["close"].iloc[-1],
            timestamp=int(pd.Timestamp.now().timestamp() * 1000),
        )

    def evaluate_window(self, df: pd.DataFrame) -> Optional[NativeSignalAction]:
        """Evaluate a candle window (alias for evaluate_df).

        Semantic alias for evaluate_df - use when working with
        sliding window or candle-based evaluation.

        Args:
            df: OHLCV DataFrame

        Returns:
            NativeSignalAction if actionable, None otherwise
        """
        return self.evaluate_df(df)
