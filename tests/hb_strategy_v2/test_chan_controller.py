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
    # New native interface returns CreateExecutorAction objects
    from hummingbot.strategy_v2.models.executor_actions import CreateExecutorAction

    assert isinstance(actions[0], CreateExecutorAction)


def test_determine_executor_actions_repeat_same_signal_is_gated_on_same_bar():
    """Repeated ENTER on the same bar should be gated to prevent executor explosion."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    controller.processed_data = {
        "signal": 1,
        "position_action": "ENTER_LONG",
    }
    first_actions = controller.determine_executor_actions()
    controller.processed_data = {
        "signal": 1,
        "position_action": "ENTER_LONG",
    }
    second_actions = controller.determine_executor_actions()
    from hummingbot.strategy_v2.models.executor_actions import CreateExecutorAction

    assert len(first_actions) > 0
    assert len(second_actions) == 0
    assert isinstance(first_actions[0], CreateExecutorAction)


def test_determine_executor_actions_hold():
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    controller.processed_data = {
        "signal": 0,
        "position_action": "HOLD",
    }
    actions = controller.determine_executor_actions()
    assert len(actions) == 0


def test_determine_executor_actions_reverse_stops_active_and_creates_new_executor():
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    controller.executors_info = [
        type("ExecutorInfoStub", (), {"id": "exec-1", "is_active": True})(),
        type("ExecutorInfoStub", (), {"id": "exec-2", "is_active": False})(),
    ]
    controller.processed_data = {
        "signal": -1,
        "position_action": "REVERSE_TO_SHORT",
    }
    actions = controller.determine_executor_actions()
    from hummingbot.strategy_v2.models.executor_actions import StopExecutorAction, CreateExecutorAction

    assert len(actions) == 2
    assert isinstance(actions[0], StopExecutorAction)
    assert actions[0].executor_id == "exec-1"
    assert isinstance(actions[1], CreateExecutorAction)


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


# === Native DirectionalTradingControllerBase Tests ===


def test_controller_inherits_from_directional_trading_base():
    """Test that ChanController inherits from DirectionalTradingControllerBase."""
    from hummingbot.strategy_v2.controllers.directional_trading_controller_base import (
        DirectionalTradingControllerBase,
    )

    assert issubclass(ChanController, DirectionalTradingControllerBase)


def test_controller_has_required_native_attributes():
    """Test that controller has all required native attributes."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    # From ControllerBase
    assert hasattr(controller, "config")
    assert hasattr(controller, "market_data_provider")
    assert hasattr(controller, "actions_queue")
    assert hasattr(controller, "processed_data")
    assert hasattr(controller, "executors_info")
    assert hasattr(controller, "positions_held")
    assert hasattr(controller, "performance_report")


def test_controller_has_abstract_methods():
    """Test that controller implements required abstract methods."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    # Required abstract methods
    assert callable(controller.update_processed_data)
    assert callable(controller.determine_executor_actions)
    assert callable(controller.to_format_status)


def test_controller_has_native_helper_methods():
    """Test that controller has native helper methods."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    # Additional native methods from DirectionalTradingControllerBase
    assert callable(controller.get_candles_config)
    assert callable(controller.create_actions_proposal)
    assert callable(controller.stop_actions_proposal)
    assert callable(controller.can_create_executor)
    assert callable(controller.get_executor_config)


def test_controller_get_candles_config():
    """Test get_candles_config returns expected config."""
    cfg = ChanControllerConfig(
        trading_pair="BTC-USDT",
        connector_name="binance_perpetual",
        candle_interval="1h",
    )
    controller = ChanController(config=cfg)
    candles_config = controller.get_candles_config()
    assert isinstance(candles_config, list)


def test_controller_to_format_status():
    """Test to_format_status returns list."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    status_lines = controller.to_format_status()
    assert isinstance(status_lines, list)


def test_controller_can_be_instantiated_with_none_actions_queue():
    """Test controller can be instantiated with actions_queue=None (for backtesting)."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg, actions_queue=None)
    assert controller.actions_queue is None


def test_controller_executors_info_initializes_as_list():
    """Test that executors_info initializes as empty list."""
    cfg = ChanControllerConfig(trading_pair="BTC-USDT")
    controller = ChanController(config=cfg)
    assert controller.executors_info == []
    assert isinstance(controller.executors_info, list)
