"""Native bridge for Hummingbot host input translation

PRIMARY PATH:
    1. Use to_dataframe() to convert market input to canonical DataFrame
    2. Use run_native_backtest(df, ...) for backtest/replay execution

This bridge translates Hummingbot-native market data objects
into the format expected by the Chan signal layer.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from hummingbot_chan.hb_integration.native_strategy import NativeChanStrategy


@dataclass
class BridgeResult:
    """Result from native bridge processing (secondary/compatibility)."""

    bars_processed: int
    actions_emitted: int
    action_history: List[Dict[str, Any]]


@dataclass
class NativeBacktestResult:
    """Structured result from native backtest execution (PRIMARY result contract).

    This is the canonical result object returned by run_native_backtest().
    """

    symbol: str
    timeframe: str
    bars_processed: int
    signals_emitted: int
    first_signal: Optional[Dict[str, Any]]
    last_signal: Optional[Dict[str, Any]]
    signal_history: List[Dict[str, Any]]
    signals_generated: int = 0
    action_transitions: int = 0
    transition_history: Optional[List[Dict[str, Any]]] = None
    last_effective_side: str = "FLAT"
    entry_count: int = 0

    def __post_init__(self):
        if self.transition_history is None:
            self.transition_history = []


class NativeBridge:
    """Bridge for translating Hummingbot-native inputs to Chan signals.

    PRIMARY PATH:
        - to_dataframe(market_input) -> pd.DataFrame  # canonical DataFrame
        - run_native_backtest(df, ...) -> NativeBacktestResult  # primary entrypoint
        - run_native_backtest_position_aware(df, ...) -> NativeBacktestResult  # position-aware

    This is the PRIMARY translation layer between Hummingbot-native
    market data and the Chan signal generation pipeline.
    """

    def __init__(
        self,
        symbol: str,
        timeframe: str = "1h",
        min_bars: int = 50,
        max_adds: int = 3,
        min_bars_between_adds: int = 3,
    ):
        self.symbol = symbol
        self.timeframe = timeframe
        self.min_bars = min_bars
        self.max_adds = max_adds
        self.min_bars_between_adds = min_bars_between_adds
        self.strategy = NativeChanStrategy(
            symbol=symbol,
            min_bars=min_bars,
            max_adds=max_adds,
            min_bars_between_adds=min_bars_between_adds,
        )

    def to_dataframe(self, market_input: Any) -> Optional[pd.DataFrame]:
        """Convert market input to canonical DataFrame (PRIMARY translation helper).

        This is the explicit DataFrame translation entrypoint. Use this to
        convert various input formats to the canonical DataFrame format required
        by the Chan signal layer.

        Supported inputs:
        - pd.DataFrame: pass through (after column normalization)
        - List[Dict]: convert candle list to DataFrame
        - Dict: convert dict with array values to DataFrame, or single candle dict

        Args:
            market_input: Market data in any supported format

        Returns:
            Canonical DataFrame with close, high, low, volume columns, or None
        """
        if market_input is None:
            return None

        if isinstance(market_input, pd.DataFrame):
            return self.translate_dataframe(market_input)

        if isinstance(market_input, list):
            if len(market_input) == 0:
                return None
            df_data = {}
            for candle in market_input:
                translated = self.translate_candle(candle)
                for k, v in translated.items():
                    if k not in df_data:
                        df_data[k] = []
                    df_data[k].append(v)
            return pd.DataFrame(df_data)

        if isinstance(market_input, dict):
            if "close" in market_input and isinstance(
                market_input["close"], (list, pd.Series)
            ):
                return pd.DataFrame(market_input)
            else:
                translated = self.translate_candle(market_input)
                return pd.DataFrame([translated])

        return None

    def translate_candle(self, candle: Dict[str, Any]) -> Dict[str, Any]:
        """Translate a single candle to OHLCV dict.

        Args:
            candle: Hummingbot-native candle dict

        Returns:
            OHLCV dict with required fields
        """
        result = {
            "close": candle.get("close", candle.get("close_price")),
            "high": candle.get("high", candle.get("high_price")),
            "low": candle.get("low", candle.get("low_price")),
            "volume": candle.get("volume", candle.get("volume", 0)),
        }
        return result

    def translate_dataframe(self, market_df: pd.DataFrame) -> pd.DataFrame:
        """Translate a DataFrame to required format.

        Args:
            market_df: Input DataFrame

        Returns:
            DataFrame with close, high, low, volume columns
        """
        cols = market_df.columns.tolist()

        close_col = next((c for c in cols if c.lower() == "close"), None)
        high_col = next((c for c in cols if c.lower() == "high"), None)
        low_col = next((c for c in cols if c.lower() == "low"), None)
        vol_col = next((c for c in cols if c.lower() in ("volume", "vol")), None)

        result = pd.DataFrame(
            {
                "close": market_df[close_col] if close_col else market_df.iloc[:, 0],
                "high": market_df[high_col] if high_col else market_df.iloc[:, 1],
                "low": market_df[low_col] if low_col else market_df.iloc[:, 2],
                "volume": market_df[vol_col] if vol_col else [0] * len(market_df),
            }
        )

        return result

    def process_market_data(self, market_data: Any) -> Optional[Dict[str, Any]]:
        """Process market data and return signal action.

        Args:
            market_data: DataFrame or dict or list of candles

        Returns:
            Signal action dict or None
        """
        if isinstance(market_data, pd.DataFrame):
            df = self.translate_dataframe(market_data)
            action = self.strategy.evaluate_df(df)
        elif isinstance(market_data, list):
            if len(market_data) == 0:
                return None
            df_data = {}
            for candle in market_data:
                translated = self.translate_candle(candle)
                for k, v in translated.items():
                    if k not in df_data:
                        df_data[k] = []
                    df_data[k].append(v)
            df = pd.DataFrame(df_data)
            action = self.strategy.evaluate_df(df)
        elif isinstance(market_data, dict):
            if "close" in market_data and isinstance(
                market_data["close"], (list, pd.Series)
            ):
                df = pd.DataFrame(market_data)
                action = self.strategy.evaluate_df(df)
            else:
                action = self.strategy.on_tick(market_data)
        else:
            return None

        if action is None:
            return None

        return {
            "action": action.action,
            "signal": action.signal.value if action.signal else None,
            "reason": action.reason,
            "price": action.price,
            "timestamp": action.timestamp,
        }

    def run_backtest(
        self,
        candles: List[Dict[str, Any]],
    ) -> BridgeResult:
        """Run backtest on list of candles.

        Args:
            candles: List of candle dicts

        Returns:
            BridgeResult with backtest summary
        """
        action_history = []
        actions_emitted = 0

        for i in range(len(candles)):
            candle_slice = candles[: i + 1]
            result = self.process_market_data(candle_slice)

            if result is not None:
                action_history.append(result)
                if result["action"] in ("BUY", "SELL"):
                    actions_emitted += 1

        return BridgeResult(
            bars_processed=len(candles),
            actions_emitted=actions_emitted,
            action_history=action_history,
        )

    def run_native_backtest(
        self,
        df: pd.DataFrame,
    ) -> NativeBacktestResult:
        """Run native backtest with DataFrame input (PRIMARY backtest entrypoint).

        This is the canonical primary entrypoint for running backtests/replays
        with the Chan signal pipeline. It accepts a DataFrame and returns
        a structured NativeBacktestResult.

        Usage:
            from hummingbot_chan.hb_integration import NativeBridge
            import pandas as pd

            df = pd.DataFrame({
                "close": [...],
                "high": [...],
                "low": [...],
                "volume": [...],
            })
            bridge = NativeBridge(symbol="BTC-USDT", min_bars=50)
            result = bridge.run_native_backtest(df)

        Args:
            df: OHLCV DataFrame with close, high, low, volume columns

        Returns:
            NativeBacktestResult with structured signal history
        """
        signal_history = []
        first_signal = None
        last_signal = None

        for i in range(self.min_bars, len(df)):
            df_slice = df.iloc[: i + 1]
            action = self.strategy.evaluate_df(df_slice)

            if action is not None:
                signal_dict = {
                    "action": action.action,
                    "signal": action.signal.value if action.signal else None,
                    "reason": action.reason,
                    "price": action.price,
                    "timestamp": action.timestamp,
                    "bar_index": i,
                }
                signal_history.append(signal_dict)

                if first_signal is None:
                    first_signal = signal_dict
                last_signal = signal_dict

        signals_emitted = sum(
            1 for s in signal_history if s["action"] in ("BUY", "SELL")
        )

        return NativeBacktestResult(
            symbol=self.symbol,
            timeframe=self.timeframe,
            bars_processed=len(df),
            signals_emitted=signals_emitted,
            first_signal=first_signal,
            last_signal=last_signal,
            signal_history=signal_history,
        )

    def run_native_backtest_position_aware(
        self,
        df: pd.DataFrame,
    ) -> NativeBacktestResult:
        """Run native backtest with position-aware semantics.

        This method uses position-aware action semantics, distinguishing between
        entering, adding, holding, and reversing positions.

        Args:
            df: OHLCV DataFrame with close, high, low, volume columns

        Returns:
            NativeBacktestResult with position-aware transition history
        """
        self.strategy.reset_position_state()

        signal_history = []
        transition_history = []
        first_signal = None
        last_signal = None

        for i in range(self.min_bars, len(df)):
            df_slice = df.iloc[: i + 1]
            action = self.strategy.evaluate_df_position_aware(
                df_slice,
                bar_index=i,
                is_fresh_actionable=True,
            )

            if action is not None:
                signal_dict = {
                    "action": action.raw_action,
                    "signal": action.signal.value if action.signal else None,
                    "reason": action.reason,
                    "price": action.price,
                    "timestamp": action.timestamp,
                    "bar_index": i,
                }
                signal_history.append(signal_dict)

                if first_signal is None:
                    first_signal = signal_dict
                last_signal = signal_dict

                transition_dict = {
                    "action": action.position_action.value,
                    "effective_side": action.effective_side,
                    "entry_count": action.entry_count,
                    "bar_index": i,
                }
                transition_history.append(transition_dict)

        signals_emitted = sum(
            1 for s in signal_history if s["action"] in ("BUY", "SELL")
        )

        action_transitions = sum(
            1 for t in transition_history if t["action"] not in ("HOLD",)
        )

        return NativeBacktestResult(
            symbol=self.symbol,
            timeframe=self.timeframe,
            bars_processed=len(df),
            signals_emitted=signals_emitted,
            first_signal=first_signal,
            last_signal=last_signal,
            signal_history=signal_history,
            signals_generated=len(signal_history),
            action_transitions=action_transitions,
            transition_history=transition_history,
            last_effective_side=self.strategy.position_resolver.state.effective_side.value,
            entry_count=self.strategy.position_resolver.state.entry_count,
        )
