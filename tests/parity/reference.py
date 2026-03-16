"""Reference wrapper for original Chan strategy - loads from source repo"""

import sys
import os
from typing import Any, Dict, Optional

import pandas as pd


SOURCE_REPO_PATH = "/home/cys/projects/crypto-quant-system"

sys.path.insert(0, SOURCE_REPO_PATH)


class DummyExchange:
    """Minimal dummy exchange for strategy instantiation."""

    def __init__(self, symbol: str):
        self.symbol = symbol


def load_original_chan_reference(
    symbol: str = "BTC/USDT", config: Optional[Dict] = None
):
    """Load and instantiate original ChanTheoryStrategy for testing.

    Args:
        symbol: Trading symbol
        config: Optional config dict for strategy

    Returns:
        Callable that takes DataFrame and returns signal string
    """
    from strategy.chan_theory import ChanTheoryStrategy
    from strategy.base_strategy import Signal

    if config is None:
        config = {}

    exchange = DummyExchange(symbol)

    strategy = ChanTheoryStrategy(exchange=exchange, symbol=symbol, **config)

    def get_signal(df: pd.DataFrame) -> str:
        market_data = {"ohlcv": df}
        result = strategy.generate_signals(market_data)

        if result == Signal.BUY:
            return "BUY"
        elif result == Signal.SELL:
            return "SELL"
        else:
            return "HOLD"

    return get_signal


def get_original_signal(df: pd.DataFrame, symbol: str = "BTC/USDT") -> str:
    """Get signal from original ChanTheoryStrategy.

    Args:
        df: OHLCV DataFrame
        symbol: Trading symbol

    Returns:
        Signal string: BUY, SELL, or HOLD
    """
    get_signal = load_original_chan_reference(symbol)
    return get_signal(df)
