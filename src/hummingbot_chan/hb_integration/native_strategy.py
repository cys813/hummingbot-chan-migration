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
from hummingbot_chan.hb_integration.position_action_semantics import (
    PositionActionResolver,
    PositionAwareActionType,
)
from hummingbot_chan.signal_engine.base import Signal


@dataclass
class NativeSignalAction:
    """Signal action output for Hummingbot-native consumption."""

    action: str
    signal: Optional[Signal]
    reason: str
    price: float
    timestamp: int


@dataclass
class NativePositionAwareAction:
    """Position-aware action output with both raw signal and resolved action."""

    raw_action: str
    position_action: PositionAwareActionType
    signal: Optional[Signal]
    reason: str
    price: float
    timestamp: int
    effective_side: str
    entry_count: int


class NativeChanStrategy:
    """Hummingbot-native strategy wrapper for Chan signals.

    This is the PRIMARY integration path to Hummingbot's native
    backtest/execution engine. It translates market data into
    Chan signal decisions and returns actionable directives
    for the Hummingbot host.

    Supports both:
    - Raw signal output via evaluate_df()
    - Position-aware action via evaluate_df_position_aware()
    """

    def __init__(
        self,
        symbol: str,
        config: Optional[ChanConfig] = None,
        min_bars: int = 50,
        max_adds: int = 3,
        min_bars_between_adds: int = 3,
    ):
        self.symbol = symbol
        self.config = config if config is not None else ChanConfig()
        self.min_bars = min_bars
        self.provider = ChanSignalProvider(
            config=self.config,
            symbol=symbol,
            min_bars=min_bars,
        )
        self.position_resolver = PositionActionResolver(
            max_adds=max_adds,
            min_bars_between_adds=min_bars_between_adds,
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

    def reset_position_state(self):
        """Reset position-aware state for fresh backtest/replay."""
        self.position_resolver.reset()

    def evaluate_df_position_aware(
        self,
        df: pd.DataFrame,
        bar_index: int = 0,
        is_fresh_actionable: bool = True,
    ) -> Optional[NativePositionAwareAction]:
        """Evaluate DataFrame with position-aware semantics (PRIMARY entrypoint).

        This method returns both the raw signal and the resolved position-aware action.

        Args:
            df: OHLCV DataFrame with at least close, high, low, volume columns
            bar_index: Current bar index for transition tracking
            is_fresh_actionable: Whether this is a fresh actionable signal event

        Returns:
            NativePositionAwareAction with both raw and position-aware output
        """
        if df is None or len(df) < self.min_bars:
            return None

        payload = self.provider.get_signal_from_df(df)

        if payload is None:
            return None

        raw_action = self._signal_to_action(payload.signal)
        raw_signal_str = payload.signal.value if payload.signal else None

        position_action = self.position_resolver.resolve(
            raw_signal=raw_signal_str,
            bar_index=bar_index,
            is_fresh_actionable=is_fresh_actionable,
        )

        return NativePositionAwareAction(
            raw_action=raw_action,
            position_action=position_action,
            signal=payload.signal,
            reason=payload.reason,
            price=df["close"].iloc[-1],
            timestamp=int(pd.Timestamp.now().timestamp() * 1000),
            effective_side=self.position_resolver.state.effective_side.value,
            entry_count=self.position_resolver.state.entry_count,
        )

    def get_position_summary(self) -> dict:
        """Get current position-aware state summary."""
        return self.position_resolver.get_summary()
