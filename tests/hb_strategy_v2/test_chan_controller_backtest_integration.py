"""Integration tests for Chan controller backtesting."""

import pandas as pd
import pytest
from hummingbot_chan.hb_strategy_v2.chan_controller import (
    ChanController,
    MockMarketDataProvider,
)
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig


def test_backtesting_integration_flow():
    """Test the full backtesting flow with controller."""
    candles = pd.DataFrame(
        {
            "close": list(range(50000, 50200)),
            "high": list(range(50100, 50300)),
            "low": list(range(49900, 50100)),
            "volume": [100] * 200,
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(
        controller_name="test_chan",
        trading_pair="BTC-USDT",
        min_bars=50,
        max_adds=3,
        min_bars_between_adds=3,
    )
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    asyncio.run(controller.update_processed_data())

    assert controller.processed_data is not None
    assert "signal" in controller.processed_data
    assert "position_action" in controller.processed_data


def test_backtesting_with_multiple_updates():
    """Test multiple update_processed_data calls in backtesting loop."""
    candles = pd.DataFrame(
        {
            "close": list(range(50000, 50200)),
            "high": list(range(50100, 50300)),
            "low": list(range(49900, 50100)),
            "volume": [100] * 200,
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(trading_pair="BTC-USDT", min_bars=50)
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    for _ in range(5):
        asyncio.run(controller.update_processed_data())

    actions = controller.determine_executor_actions()
    assert isinstance(actions, list)


def test_backtesting_with_position_aware():
    """Test backtesting with position-aware action semantics."""
    candles = pd.DataFrame(
        {
            "close": list(range(50000, 50200)),
            "high": list(range(50100, 50300)),
            "low": list(range(49900, 50100)),
            "volume": [100] * 200,
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(
        trading_pair="BTC-USDT",
        min_bars=50,
        max_adds=3,
        min_bars_between_adds=3,
    )
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    asyncio.run(controller.update_processed_data())

    assert "effective_side" in controller.processed_data
    assert "entry_count" in controller.processed_data


def test_controller_config_for_backtesting():
    """Test that config is suitable for backtesting."""
    cfg = ChanControllerConfig(
        controller_name="chan_backtest",
        connector_name="binance_perpetual",
        trading_pair="BTC-USDT",
        candle_interval="1h",
        min_bars=50,
        max_adds=3,
        min_bars_between_adds=3,
    )
    assert cfg.min_bars == 50
    assert cfg.max_adds == 3
    assert cfg.min_bars_between_adds == 3
