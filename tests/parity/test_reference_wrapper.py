import pandas as pd
import pytest
from tests.parity.reference import load_original_chan_reference, get_original_signal


def test_reference_wrapper_exposes_signal_callable():
    ref = load_original_chan_reference(symbol="BTC/USDT")
    assert callable(ref)


def test_reference_wrapper_returns_signal():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    ref = load_original_chan_reference(symbol="BTC/USDT")
    signal = ref(df)
    assert signal in ("BUY", "SELL", "HOLD")


def test_get_original_signal():
    df = pd.DataFrame(
        {
            "close": list(range(100, 200)),
            "high": list(range(100, 200)),
            "low": list(range(100, 200)),
            "volume": [10] * 100,
        }
    )
    signal = get_original_signal(df)
    assert signal in ("BUY", "SELL", "HOLD")
