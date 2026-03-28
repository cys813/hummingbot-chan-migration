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


# === BacktestingEngineBase Compatibility Tests ===


def test_config_get_controller_class_resolves():
    """Test that config.get_controller_class() resolves to ChanController."""
    cfg = ChanControllerConfig()
    controller_class = cfg.get_controller_class()
    assert controller_class is not None
    assert controller_class.__name__ == "ChanController"


def test_controller_can_be_instantiated_for_backtesting():
    """Test controller can be instantiated for backtesting (actions_queue=None)."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg, actions_queue=None)
    assert controller.config is not None
    assert controller.actions_queue is None
    assert controller.market_data_provider is not None


def test_controller_update_and_determine_actions_flow():
    """Test the flow of update_processed_data -> determine_executor_actions."""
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
    )
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    # This is the flow BacktestingEngineBase uses
    asyncio.run(controller.update_processed_data())
    actions = controller.determine_executor_actions()

    # Verify processed_data was updated
    assert "signal" in controller.processed_data
    assert "position_action" in controller.processed_data

    # Verify actions were determined
    assert isinstance(actions, list)


def test_controller_does_not_create_executors_on_every_bar_when_cooldown_blocks_repeat_entries():
    """Regression test: repeated actionable bars should not bypass cooldown/max executor gating."""
    candles = pd.DataFrame(
        {
            "close": list(range(50000, 50350)),
            "high": list(range(50100, 50450)),
            "low": list(range(49900, 50250)),
            "volume": [100] * 350,
        }
    )
    provider = MockMarketDataProvider(candles_data=candles)
    cfg = ChanControllerConfig(
        trading_pair="BTC-USDT",
        min_bars=50,
        max_executors_per_side=1,
        cooldown_time=999999,
    )
    controller = ChanController(config=cfg, market_data_provider=provider)
    import asyncio

    asyncio.run(controller.update_processed_data())
    first_actions = controller.determine_executor_actions()

    # Simulate one active executor already exists on the same side
    from types import SimpleNamespace

    controller.executors_info = [
        SimpleNamespace(is_active=True, side="BUY", timestamp=0, id="exec-1")
    ]
    second_actions = controller.determine_executor_actions()

    assert isinstance(first_actions, list)
    assert isinstance(second_actions, list)
    assert len(second_actions) == 0


def test_controller_candles_config_for_backtesting():
    """Test that controller returns proper candles config for backtesting."""
    cfg = ChanControllerConfig(
        trading_pair="BTC-USDT",
        connector_name="binance_perpetual",
        candle_interval="1h",
        min_bars=50,
    )
    controller = ChanController(config=cfg)
    candles_config = controller.get_candles_config()

    assert isinstance(candles_config, list)
    assert len(candles_config) > 0
    # Verify config has the right structure
    config = candles_config[0]
    assert config.trading_pair == "BTC-USDT"
    assert config.connector == "binance_perpetual"
    assert config.interval == "1h"


def test_controller_processed_features_include_signal_and_position_action_history():
    """Controller should publish per-bar signal history for backtesting merge_asof flow."""
    candles = pd.DataFrame(
        {
            "timestamp": list(range(200)),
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

    features = controller.processed_data.get("features")
    assert features is not None
    assert not features.empty
    assert "timestamp" in features.columns
    assert "signal" in features.columns
    assert "position_action" in features.columns
    assert len(features) == len(candles)
