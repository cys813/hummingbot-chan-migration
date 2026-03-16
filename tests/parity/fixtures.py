"""Parity test fixtures - OHLCV data loaders for signal parity testing"""

import os
from typing import Optional

import pandas as pd


DATA_SOURCE_DIR = "/home/cys/projects/crypto-quant-system/data"

FIXTURE_ALIASES = {
    "BTC_USDT_1h": "BTC_USDT_1h.csv",
    "BTC_USDT_15m": "BTC_USDT_15m.csv",
    "ETH_USDT_1h": "ETH_USDT_1h.csv",
    "ETH_USDT_15m": "ETH_USDT_15m.csv",
    "SOL_USDT_1h": "SOL_USDT_1h.csv",
    "SOL_USDT_15m": "SOL_USDT_15m.csv",
}


def load_csv_fixture(
    alias: str,
    start_idx: Optional[int] = None,
    end_idx: Optional[int] = None,
) -> pd.DataFrame:
    """Load OHLCV fixture from source repo data directory.

    Args:
        alias: Fixture alias (e.g., "BTC_USDT_1h")
        start_idx: Optional start index for windowing
        end_idx: Optional end index for windowing

    Returns:
        DataFrame with columns: close, high, low, volume
    """
    if alias not in FIXTURE_ALIASES:
        raise ValueError(
            f"Unknown fixture alias: {alias}. Available: {list(FIXTURE_ALIASES.keys())}"
        )

    csv_path = os.path.join(DATA_SOURCE_DIR, FIXTURE_ALIASES[alias])

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"Fixture file not found: {csv_path}")

    df = pd.read_csv(csv_path)

    result = pd.DataFrame(
        {
            "close": df["close"].values,
            "high": df["high"].values,
            "low": df["low"].values,
            "volume": df["volume"].values,
        }
    )

    if start_idx is not None or end_idx is not None:
        result = result.iloc[start_idx:end_idx]

    return result


def get_fixture_info(alias: str) -> dict:
    """Get information about a fixture."""
    df = load_csv_fixture(alias)
    return {
        "alias": alias,
        "total_bars": len(df),
        "columns": list(df.columns),
    }
