"""Tests for Chan controller config."""

import pytest
from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig


def test_chan_controller_config_stores_connector_and_pair():
    cfg = ChanControllerConfig(
        controller_name="chan_controller",
        controller_type="directional_trading",
        connector_name="okx_perpetual",
        trading_pair="BTC-USDT",
    )
    assert cfg.connector_name == "okx_perpetual"
    assert cfg.trading_pair == "BTC-USDT"


def test_chan_controller_config_defaults():
    cfg = ChanControllerConfig()
    assert cfg.controller_name == "chan_controller"
    assert cfg.controller_type == "directional_trading"
    assert cfg.connector_name == "binance_perpetual"
    assert cfg.trading_pair == "BTC-USDT"
    assert cfg.candle_interval == "15m"
    assert cfg.min_bars == 50
    assert cfg.max_adds == 3
    assert cfg.min_bars_between_adds == 3


def test_chan_controller_config_custom_values():
    cfg = ChanControllerConfig(
        connector_name="coinbase",
        trading_pair="ETH-USDT",
        candle_interval="4h",
        min_bars=100,
        max_adds=5,
        min_bars_between_adds=5,
    )
    assert cfg.connector_name == "coinbase"
    assert cfg.trading_pair == "ETH-USDT"
    assert cfg.candle_interval == "4h"
    assert cfg.min_bars == 100
    assert cfg.max_adds == 5
    assert cfg.min_bars_between_adds == 5


# === Native DirectionalTradingControllerConfigBase Tests ===


def test_config_inherits_from_directional_trading_config_base():
    """Test that ChanControllerConfig inherits from DirectionalTradingControllerConfigBase."""
    from hummingbot.strategy_v2.controllers.directional_trading_controller_base import (
        DirectionalTradingControllerConfigBase,
    )

    assert issubclass(ChanControllerConfig, DirectionalTradingControllerConfigBase)


def test_config_has_required_native_fields():
    """Test that config has all required native fields."""
    cfg = ChanControllerConfig()
    # Required native fields from ControllerConfigBase
    assert hasattr(cfg, "id")
    assert hasattr(cfg, "controller_name")
    assert hasattr(cfg, "controller_type")
    assert hasattr(cfg, "total_amount_quote")
    assert hasattr(cfg, "manual_kill_switch")
    # Fields from DirectionalTradingControllerConfigBase
    assert hasattr(cfg, "connector_name")
    assert hasattr(cfg, "trading_pair")
    assert hasattr(cfg, "max_executors_per_side")
    assert hasattr(cfg, "cooldown_time")
    assert hasattr(cfg, "leverage")
    assert hasattr(cfg, "position_mode")


def test_config_has_triple_barrier_config():
    """Test that config has triple_barrier_config property."""
    cfg = ChanControllerConfig()
    assert hasattr(cfg, "triple_barrier_config")
    # Should be a TripleBarrierConfig object
    tbc = cfg.triple_barrier_config
    assert tbc is not None


def test_config_has_update_markets_method():
    """Test that config has update_markets method."""
    cfg = ChanControllerConfig()
    assert hasattr(cfg, "update_markets")
    assert callable(cfg.update_markets)


def test_config_get_controller_class_method():
    """Test that config has get_controller_class method from base."""
    cfg = ChanControllerConfig()
    assert hasattr(cfg, "get_controller_class")
    assert callable(cfg.get_controller_class)


def test_config_has_chan_specific_fields():
    """Test that config preserves Chan-specific fields."""
    cfg = ChanControllerConfig(
        candle_interval="4h",
        min_bars=100,
        max_adds=5,
        min_bars_between_adds=5,
    )
    assert cfg.candle_interval == "4h"
    assert cfg.min_bars == 100
    assert cfg.max_adds == 5
    assert cfg.min_bars_between_adds == 5


def test_config_has_candles_config():
    """Test that config has candles_config field required by BacktestingEngineBase."""
    cfg = ChanControllerConfig()
    assert hasattr(cfg, "candles_config")
    assert isinstance(cfg.candles_config, list)


def test_config_is_pydantic_model():
    """Test that config is a Pydantic model."""
    from pydantic import BaseModel

    cfg = ChanControllerConfig()
    assert isinstance(cfg, BaseModel)


def test_config_uses_chan_calibrated_default_barriers():
    """Chan controller should use calibrated defaults instead of generic directional defaults."""
    cfg = ChanControllerConfig()
    assert cfg.time_limit == 3600
    assert str(cfg.take_profit) == "0.05"
    assert str(cfg.stop_loss) == "0.05"
