"""Tests for Chan controller."""

import pandas as pd
import pytest
from hummingbot_chan.hb_strategy_v2.chan_controller import (
    ChanController,
    MockMarketDataProvider,
)
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig


def test_chan_controller_initializes_with_config():
    cfg = ChanControllerConfig(
        controller_name="chan_controller",
        controller_type="directional_trading",
        connector_name="okx_perpetual",
        trading_pair="BTC-USDT",
    )
    controller = ChanController(config=cfg)
    assert controller.config.trading_pair == "BTC-USDT"


def test_chan_controller_with_mock_market_data_provider():
    candles = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(trading_pair="BTC-USDT", min_bars=50)
    controller = ChanController(config=cfg, market_data_provider=provider)
    assert controller.market_data_provider is not None


def test_update_processed_data():
    candles = pd.DataFrame(
        {
            "close": list(range(50000, 50100)),
            "high": list(range(50100, 50200)),
            "low": list(range(49900, 50000)),
            "volume": [100] * 100,
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(trading_pair="BTC-USDT", min_bars=50)
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    asyncio.run(controller.update_processed_data())
    assert "signal" in controller.processed_data
    assert "position_action" in controller.processed_data
    assert "effective_side" in controller.processed_data


def test_update_processed_data_with_insufficient_bars():
    candles = pd.DataFrame(
        {
            "close": [50000, 50100],
            "high": [50100, 50200],
            "low": [49900, 50000],
            "volume": [100, 100],
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(trading_pair="BTC-USDT", min_bars=50)
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    asyncio.run(controller.update_processed_data())
    assert controller.processed_data["signal"] == 0


def test_determine_executor_actions():
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    controller.processed_data = {
        "signal": 1,
        "position_action": "ENTER_LONG",
    }
    actions = controller.determine_executor_actions()
    assert len(actions) > 0
    assert actions[0]["action"] == "create"


def test_determine_executor_actions_hold():
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    controller.processed_data = {
        "signal": 0,
        "position_action": "HOLD",
    }
    actions = controller.determine_executor_actions()
    assert len(actions) == 0


def test_get_status():
    cfg = ChanControllerConfig(
        controller_name="test_controller",
        trading_pair="BTC-USDT",
    )
    controller = ChanController(config=cfg)
    status = controller.get_status()
    assert status["controller_name"] == "test_controller"
    assert status["trading_pair"] == "BTC-USDT"
    assert "processed_data" in status


def test_controller_has_signal_provider():
    cfg = ChanControllerConfig(trading_pair="BTC-USDT", min_bars=50)
    controller = ChanController(config=cfg)
    assert controller.signal_provider is not None


def test_controller_has_position_resolver():
    cfg = ChanControllerConfig(
        trading_pair="BTC-USDT", max_adds=3, min_bars_between_adds=3
    )
    controller = ChanController(config=cfg)
    assert controller.position_resolver is not None
    assert controller.position_resolver.state.max_adds == 3
    assert controller.position_resolver.state.min_bars_between_adds == 3
