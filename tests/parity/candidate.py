"""Candidate wrapper for migrated Chan signal provider"""

from typing import Optional

import pandas as pd

from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.signal_engine.base import Signal


def load_migrated_chan_candidate(
    symbol: str = "UNKNOWN", config: Optional[ChanConfig] = None
):
    """Load and instantiate migrated ChanSignalProvider for testing.

    Args:
        symbol: Trading symbol
        config: Optional ChanConfig

    Returns:
        Callable that takes DataFrame and returns signal string or None
    """
    if config is None:
        config = ChanConfig()

    provider = ChanSignalProvider(config=config, symbol=symbol, min_bars=50)

    def get_signal(df: pd.DataFrame) -> Optional[str]:
        payload = provider.get_signal_from_df(df)
        if payload is None:
            return None
        return payload.signal.value

    return get_signal


def get_migrated_signal(df: pd.DataFrame, symbol: str = "UNKNOWN") -> Optional[str]:
    """Get signal from migrated ChanSignalProvider.

    Args:
        df: OHLCV DataFrame
        symbol: Trading symbol

    Returns:
        Signal string: LONG, SHORT, or None (meaning HOLD)
    """
    get_signal = load_migrated_chan_candidate(symbol)
    return get_signal(df)
