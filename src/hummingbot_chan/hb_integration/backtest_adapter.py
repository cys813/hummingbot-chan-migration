"""Backtest adapter for Hummingbot-style replay.

.. deprecated::
    This module is TRANSITIONAL. The new primary path uses:
    - `native_bridge.NativeBridge.run_backtest()` - Native backtest flow

    This file is kept for backward compatibility only.
"""

from dataclasses import dataclass, field
from typing import Iterator, List, Optional

import pandas as pd

from hummingbot_chan.hb_integration.signal_strategy import (
    HummingbotSignalStrategy,
    SignalDecision,
)


@dataclass
class BacktestResult:
    """Lightweight result capture for backtest run."""

    bars_processed: int
    signals_emitted: int
    first_signal: str
    last_signal: str
    signal_history: List[SignalDecision] = field(default_factory=list)


class BacktestAdapter:
    """Backtest adapter for Hummingbot-style replay.

    This adapter handles:
    - loading or accepting fixture data,
    - bridging replay data into signal strategy wrapper,
    - lightweight result/summary capture.
    """

    def __init__(
        self,
        symbol: str,
        timeframe: str = "1h",
        min_bars: int = 50,
    ):
        self.symbol = symbol
        self.timeframe = timeframe
        self.min_bars = min_bars
        self.strategy = HummingbotSignalStrategy(
            symbol=symbol,
            min_bars=min_bars,
        )
        self._data: Optional[pd.DataFrame] = None

    def load_fixture(self, df: pd.DataFrame) -> None:
        """Load fixture data for backtest.

        Args:
            df: OHLCV DataFrame
        """
        self._data = df

    def load_from_csv(self, csv_path: str) -> None:
        """Load fixture data from CSV file.

        Args:
            csv_path: Path to CSV file
        """
        df = pd.read_csv(csv_path)
        self._data = pd.DataFrame(
            {
                "close": df["close"].values,
                "high": df["high"].values,
                "low": df["low"].values,
                "volume": df["volume"].values,
            }
        )

    def iterate_bars(self, start_idx: int = 0) -> Iterator[pd.DataFrame]:
        """Iterate through bars for replay.

        Args:
            start_idx: Starting bar index

        Yields:
            DataFrame up to current bar index
        """
        if self._data is None:
            raise ValueError("No data loaded. Call load_fixture() first.")

        for i in range(start_idx, len(self._data)):
            yield self._data.iloc[: i + 1].copy()

    def run_backtest(
        self,
        start_idx: int = 0,
        end_idx: Optional[int] = None,
    ) -> BacktestResult:
        """Run backtest on loaded data.

        Args:
            start_idx: Starting bar index
            end_idx: Ending bar index (None = all remaining)

        Returns:
            BacktestResult with summary
        """
        if self._data is None:
            raise ValueError("No data loaded. Call load_fixture() first.")

        if end_idx is None:
            end_idx = len(self._data)

        signal_history: List[SignalDecision] = []
        signals_emitted = 0

        for df in self.iterate_bars(start_idx):
            if len(df) > end_idx:
                break

            decision = self.strategy.evaluate(df)
            signal_history.append(decision)

            if decision.signal is not None:
                signals_emitted += 1

        first_signal = (
            signal_history[0].signal.value
            if signal_history and signal_history[0].signal is not None
            else "NONE"
        )
        last_signal = (
            signal_history[-1].signal.value
            if signal_history and signal_history[-1].signal is not None
            else "NONE"
        )

        return BacktestResult(
            bars_processed=len(signal_history),
            signals_emitted=signals_emitted,
            first_signal=first_signal,
            last_signal=last_signal,
            signal_history=signal_history,
        )

    @property
    def data(self) -> Optional[pd.DataFrame]:
        """Get loaded data."""
        return self._data

    @property
    def data_length(self) -> int:
        """Get length of loaded data."""
        return len(self._data) if self._data is not None else 0
