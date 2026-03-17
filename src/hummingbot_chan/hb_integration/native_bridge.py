"""Native bridge for Hummingbot host input translation

This bridge translates Hummingbot-native market data objects
into the format expected by the Chan signal layer.
"""

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import pandas as pd

from hummingbot_chan.hb_integration.native_strategy import NativeChanStrategy


@dataclass
class BridgeResult:
    """Result from native bridge processing."""

    bars_processed: int
    actions_emitted: int
    action_history: List[Dict[str, Any]]


class NativeBridge:
    """Bridge for translating Hummingbot-native inputs to Chan signals.

    This is the PRIMARY translation layer between Hummingbot-native
    market data and the Chan signal generation pipeline.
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
        self.strategy = NativeChanStrategy(
            symbol=symbol,
            min_bars=min_bars,
        )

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
