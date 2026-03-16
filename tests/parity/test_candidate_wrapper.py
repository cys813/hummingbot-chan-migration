import pandas as pd
import pytest
from tests.parity.candidate import load_migrated_chan_candidate, get_migrated_signal


def test_candidate_wrapper_exposes_signal_callable():
    candidate = load_migrated_chan_candidate(symbol="BTC/USDT")
    assert callable(candidate)


def test_candidate_wrapper_returns_signal_or_none():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    candidate = load_migrated_chan_candidate(symbol="BTC/USDT")
    signal = candidate(df)
    assert signal is None or signal in ("LONG", "SHORT")


def test_get_migrated_signal():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    signal = get_migrated_signal(df)
    assert signal is None or signal in ("LONG", "SHORT")
