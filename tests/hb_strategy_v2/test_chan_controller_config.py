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
    assert cfg.candle_interval == "1h"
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
