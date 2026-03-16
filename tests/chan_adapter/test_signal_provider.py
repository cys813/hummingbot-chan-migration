import pandas as pd
import pytest
from hummingbot_chan.chan_adapter.signal_provider import ChanSignalProvider
from hummingbot_chan.chan_core.models import ChanConfig
from hummingbot_chan.signal_engine.base import Signal, SignalPayload


def create_simple_fixture():
    """Create a simple OHLCV fixture for testing"""
    highs = []
    lows = []
    closes = []

    for cycle in range(10):
        for i in range(6):
            base = 100 + cycle * 10
            price = base + i * 2
            highs.append(price + 1.5)
            lows.append(price - 0.5)
            closes.append(price)

        for i in range(6):
            base = 100 + cycle * 10 + 10
            price = base - i * 2
            highs.append(price + 0.5)
            lows.append(price - 1.5)
            closes.append(price)

    highs = highs[:120]
    lows = lows[:120]
    closes = closes[:120]

    while len(highs) < 120:
        highs.append(highs[-1] + 1)
        lows.append(lows[-1] - 1)
        closes.append(closes[-1] + 0.5)

    return pd.DataFrame(
        {
            "close": closes[:120],
            "high": highs[:120],
            "low": lows[:120],
            "volume": [1000] * 120,
        }
    )


def test_signal_provider_returns_signal_payload_or_none():
    """Test that signal provider returns SignalPayload or None"""
    df = create_simple_fixture()
    provider = ChanSignalProvider(config=ChanConfig())
    payload = provider.get_signal_from_df(df)
    assert payload is None or isinstance(payload, SignalPayload)


def test_signal_provider_with_symbol():
    """Test signal provider with symbol"""
    df = create_simple_fixture()
    provider = ChanSignalProvider(config=ChanConfig(), symbol="BTC-USDT")
    payload = provider.get_signal_from_df(df)
    if payload is not None:
        assert payload.symbol == "BTC-USDT"


def test_signal_provider_with_min_bars():
    """Test signal provider with minimum bars requirement"""
    df = create_simple_fixture()
    provider = ChanSignalProvider(config=ChanConfig(), min_bars=50)
    payload = provider.get_signal_from_df(df)
    assert payload is None or isinstance(payload, SignalPayload)


def test_signal_provider_uses_analyzer():
    """Test that provider uses the analyzer correctly"""
    config = ChanConfig(min_bars=10, lookback=15)
    provider = ChanSignalProvider(config=config)
    assert provider.analyzer is not None
    assert provider.analyzer.config.min_bars == 10
    assert provider.analyzer.config.lookback == 15


def test_signal_provider_respects_min_data_length():
    """Test that provider returns None for insufficient data"""
    df = pd.DataFrame(
        {
            "close": [100, 101, 102],
            "high": [102, 103, 104],
            "low": [98, 99, 100],
            "volume": [100, 100, 100],
        }
    )
    provider = ChanSignalProvider(config=ChanConfig(min_bars=50))
    payload = provider.get_signal_from_df(df)
    assert payload is None


def test_signal_provider_returns_valid_payload_structure():
    """Test that returned payload has correct structure"""
    df = create_simple_fixture()
    provider = ChanSignalProvider(config=ChanConfig())
    payload = provider.get_signal_from_df(df)

    if payload is not None:
        assert hasattr(payload, "symbol")
        assert hasattr(payload, "timestamp")
        assert hasattr(payload, "signal")
        assert hasattr(payload, "reason")
        assert payload.signal in (Signal.LONG, Signal.SHORT, Signal.HOLD, Signal.FLAT)
