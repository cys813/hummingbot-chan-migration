"""Hummingbot-facing signal strategy wrapper.

.. deprecated::
    This module is TRANSITIONAL. The new primary path uses:
    - `native_strategy.NativeChanStrategy` - Native Chan strategy wrapper
    - `native_bridge.NativeBridge` - Market data translation

    This file is kept for backward compatibility only.
"""

from dataclasses import dataclass
from typing import Optional

import pandas as pd

from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.signal_engine.base import Signal


@dataclass
class SignalDecision:
    """Signal decision output from the strategy wrapper."""

    signal: Optional[Signal]
    reason: str
    bar_idx: int
    price: float


class HummingbotSignalStrategy:
    """Hummingbot-facing signal strategy wrapper.

    This wrapper translates Chan signal provider outputs into
    a format consumable by Hummingbot backtest/strategy hosts.
    """

    def __init__(
        self,
        symbol: str,
        chan_config: Optional[ChanConfig] = None,
        min_bars: int = 50,
    ):
        self.symbol = symbol
        self.config = chan_config if chan_config is not None else ChanConfig()
        self.min_bars = min_bars
        self.provider = ChanSignalProvider(
            config=self.config,
            symbol=symbol,
            min_bars=min_bars,
        )

    def evaluate(self, df: pd.DataFrame) -> SignalDecision:
        """Evaluate current market state and produce signal decision.

        Args:
            df: OHLCV DataFrame with columns: close, high, low, volume

        Returns:
            SignalDecision with signal, reason, bar index, and price
        """
        if df is None or len(df) < self.min_bars:
            return SignalDecision(
                signal=None,
                reason="Insufficient bars",
                bar_idx=len(df) - 1 if df is not None and len(df) > 0 else 0,
                price=df["close"].iloc[-1] if df is not None and len(df) > 0 else 0.0,
            )

        bar_idx = len(df) - 1
        current_price = df["close"].iloc[-1]

        payload = self.provider.get_signal_from_df(df)

        if payload is None:
            return SignalDecision(
                signal=None,
                reason="No actionable signal",
                bar_idx=bar_idx,
                price=current_price,
            )

        return SignalDecision(
            signal=payload.signal,
            reason=payload.reason,
            bar_idx=bar_idx,
            price=current_price,
        )

    def get_current_signal(self, df: pd.DataFrame) -> Optional[Signal]:
        """Get current signal value (convenience method).

        Args:
            df: OHLCV DataFrame

        Returns:
            Signal.LONG, Signal.SHORT, or None
        """
        decision = self.evaluate(df)
        return decision.signal
