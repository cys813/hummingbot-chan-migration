"""Local backtesting engine wrapper for CSV-based backtesting."""

import asyncio
from pathlib import Path
from typing import Optional, Union

import pandas as pd

from hummingbot.data_feed.candles_feed.data_types import CandlesConfig
from hummingbot.strategy_v2.backtesting.backtesting_engine_base import (
    BacktestingEngineBase,
)
from hummingbot.strategy_v2.backtesting.backtesting_data_provider import (
    BacktestingDataProvider,
)


def _ensure_epoch_index_fixed(
    df: pd.DataFrame,
    timestamp_column: str = "timestamp",
    keep_original: bool = True,
    index_name: str = "epoch_seconds",
) -> pd.DataFrame:
    """Fixed version that returns float index to match Hummingbot's executor simulator."""
    if df.index.name == index_name or df.empty:
        return df

    if isinstance(df.index, pd.DatetimeIndex):
        df.index = df.index.map(pd.Timestamp.timestamp)
    elif timestamp_column in df.columns:
        df = df.set_index(timestamp_column, drop=not keep_original)
        if not pd.api.types.is_numeric_dtype(df.index):
            df.index = pd.to_datetime(df.index).map(pd.Timestamp.timestamp)
    else:
        raise ValueError(
            f"Cannot create timestamp index: no '{timestamp_column}' column found"
        )

    df.sort_index(inplace=True)
    df.index = df.index.astype(float)
    df.index.name = index_name

    if timestamp_column in df.columns:
        df[timestamp_column] = df[timestamp_column].astype(float)

    return df


BacktestingDataProvider.ensure_epoch_index = staticmethod(_ensure_epoch_index_fixed)


class LocalBacktestingEngine:
    """Wrapper around BacktestingEngineBase that uses local CSV data.

    This engine:
    1. Loads CSV data into the proper format for backtesting
    2. Pre-injects candles into the data provider before engine runs
    3. Runs the standard BacktestingEngineBase flow

    Usage:
        engine = LocalBacktestingEngine(csv_path="data/BTC_USDT_1h.csv")
        result = await engine.run(
            controller_config=cfg,
            trading_pair="BTC-USDT",
            connector_name="binance_perpetual",
            interval="1h",
        )
    """

    def __init__(
        self,
        csv_data: Optional[pd.DataFrame] = None,
        csv_path: Optional[str] = None,
    ):
        if csv_path:
            self.csv_df = pd.read_csv(csv_path)
        elif csv_data is not None:
            self.csv_df = csv_data
        else:
            raise ValueError("Must provide either csv_data or csv_path")

    def _prepare_candles_df(
        self, connector: str, trading_pair: str, interval: str
    ) -> pd.DataFrame:
        df = self.csv_df.copy()

        required_cols = ["timestamp", "open", "high", "low", "close", "volume"]
        missing = [c for c in required_cols if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")

        candles_df = df[required_cols].copy()

        return candles_df

    def _get_candles_key(self, connector: str, trading_pair: str, interval: str) -> str:
        """Generate the key used by BacktestingDataProvider for caching."""
        return f"{connector}_{trading_pair}_{interval}"

    async def run(
        self,
        controller_config,
        trading_pair: str,
        connector_name: str = "binance_perpetual",
        interval: str = "1h",
    ):
        """Run backtest with local CSV data.

        Args:
            controller_config: ChanControllerConfig instance
            trading_pair: Trading pair (e.g., "BTC-USDT")
            connector_name: Connector name (e.g., "binance_perpetual")
            interval: Candle interval (e.g., "1h")

        Returns:
            Backtest result dict with executors and summary
        """
        # Prepare candles
        candles_df = self._prepare_candles_df(connector_name, trading_pair, interval)

        # Create engine
        engine = BacktestingEngineBase()

        # Pre-inject candles into the data provider
        candles_key = self._get_candles_key(connector_name, trading_pair, interval)
        engine.backtesting_data_provider.candles_feeds[candles_key] = candles_df

        # Set time range
        start_ts = int(self.csv_df["timestamp"].min())
        end_ts = int(self.csv_df["timestamp"].max())
        engine.backtesting_data_provider.update_backtesting_time(start_ts, end_ts)
        engine.backtesting_resolution = interval

        # Run backtest
        result = await engine.run_backtesting(
            controller_config=controller_config,
            start=start_ts,
            end=end_ts,
            backtesting_resolution=interval,
        )

        return result


async def run_local_backtest(
    csv_path: str,
    controller_config,
    trading_pair: str = "BTC-USDT",
    connector_name: str = "binance_perpetual",
    interval: str = "1h",
):
    """Convenience function to run a local backtest.

    Args:
        csv_path: Path to CSV file with OHLCV data
        controller_config: ChanControllerConfig instance
        trading_pair: Trading pair
        connector_name: Connector name
        interval: Candle interval

    Returns:
        Backtest result dict
    """
    engine = LocalBacktestingEngine(csv_path=csv_path)
    return await engine.run(
        controller_config=controller_config,
        trading_pair=trading_pair,
        connector_name=connector_name,
        interval=interval,
    )
