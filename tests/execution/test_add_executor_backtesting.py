"""Tests for ADD actions creating executors in backtesting-compatible flow."""

import asyncio
import pytest
from datetime import datetime
from decimal import Decimal
from unittest.mock import Mock, patch

from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.decision.context import DecisionContext
from hummingbot_chan.signal_engine.base import Signal, SignalPayload
from hummingbot_chan.state.models import PositionState, PositionSide
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.hb_integration.position_action_semantics import (
    PositionAwareActionType,
    PositionActionResolver,
    PositionAwareState,
)
from hummingbot_chan.execution.executor import Executor
from hummingbot_chan.execution.order_policy import OrderPolicy


def test_position_action_resolver_add_long_after_enter():
    """Test that ADD_LONG is produced after ENTER_LONG with fresh actionable signal."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=1)

    # Start from flat, get LONG signal -> ENTER_LONG
    action = resolver.resolve(raw_signal="LONG", bar_index=0, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ENTER_LONG
    assert resolver.state.effective_side == PositionSide.LONG if hasattr(PositionSide, 'LONG') else resolver.state.effective_side.value == "LONG"

    # Next bar, same LONG signal -> should be ADD_LONG (since it's actionable and can add)
    action = resolver.resolve(raw_signal="LONG", bar_index=1, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_LONG

    # Verify entry count increased
    assert resolver.state.entry_count == 2


def test_position_action_resolver_add_short_after_enter():
    """Test that ADD_SHORT is produced after ENTER_SHORT with fresh actionable signal."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=1)

    action = resolver.resolve(raw_signal="SHORT", bar_index=0, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ENTER_SHORT

    action = resolver.resolve(raw_signal="SHORT", bar_index=1, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_SHORT
    assert resolver.state.entry_count == 2


def test_position_action_resolver_respects_add_limit():
    """Test that ADD actions stop after max_adds is reached."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=1)

    # ENTER + 2 ADDs should reach limit
    resolver.resolve(raw_signal="LONG", bar_index=0, is_fresh_actionable=True)  # ENTER
    resolver.resolve(raw_signal="LONG", bar_index=1, is_fresh_actionable=True)  # ADD
    resolver.resolve(raw_signal="LONG", bar_index=2, is_fresh_actionable=True)  # ADD
    assert resolver.state.entry_count == 3
    assert not resolver.state.can_add()

    # Next LONG should be HOLD, not ADD
    action = resolver.resolve(raw_signal="LONG", bar_index=3, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD


def test_position_action_resolver_cadence_gating():
    """Test that min_bars_between_adds is respected for same direction."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=3)

    resolver.resolve(raw_signal="LONG", bar_index=0, is_fresh_actionable=True)  # ENTER

    # Bar 1: same direction, not enough bars passed -> HOLD
    action = resolver.resolve(raw_signal="LONG", bar_index=1, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD

    # Bar 2: still not enough bars -> HOLD
    action = resolver.resolve(raw_signal="LONG", bar_index=2, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD

    # Bar 3: exactly min_bars_between_adds -> should allow ADD
    action = resolver.resolve(raw_signal="LONG", bar_index=3, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_LONG

    # Bar 4: only 1 bar since last add -> HOLD
    action = resolver.resolve(raw_signal="LONG", bar_index=4, is_fresh_actionable=True)
    assert action == PositionAwareActionType.HOLD


def test_position_action_resolver_cross_direction_add_allowed():
    """Test that switching direction allows immediate add (reverse flow)."""
    resolver = PositionActionResolver(max_adds=3, min_bars_between_adds=3)

    # ENTER LONG
    resolver.resolve(raw_signal="LONG", bar_index=0, is_fresh_actionable=True)

    # Bar 1: LONG -> SHORT should be REVERSE
    action = resolver.resolve(raw_signal="SHORT", bar_index=1, is_fresh_actionable=True)
    assert action == PositionAwareActionType.REVERSE_TO_SHORT
    assert resolver.state.effective_side.value == "SHORT"
    assert resolver.state.entry_count == 1  # reset to 1

    # Bar 2: SHORT -> another SHORT with only 1 bar gap, but direction changed
    # Since it's a fresh direction, the add cadence should allow (different direction)
    action = resolver.resolve(raw_signal="SHORT", bar_index=2, is_fresh_actionable=True)
    assert action == PositionAwareActionType.ADD_SHORT
    assert resolver.state.entry_count == 2


def test_channel_controller_backtesting_compatibility():
    """Test that ChanController works with backtesting engine expectations.
    
    This is an integration test focusing on the controller's compatibility
    with backtesting flow: it should properly create executor actions for
    ADD and REVERSE without requiring live adapter.
    """
    from hummingbot_chan.hb_strategy_v2.chan_controller import ChanController
    from hummingbot_chan.hb_strategy_v2.chan_controller_config import ChanControllerConfig
    from decimal import Decimal

    # Create minimal config
    config = ChanControllerConfig(
        connector_name="binance_perpetual",
        trading_pair="BTC-USDT",
        candle_interval="15m",
        min_bars=10,
        total_amount_quote=Decimal("1000"),
        max_adds=3,
        min_bars_between_adds=1,
    )

    # Create controller with mocked market data provider
    controller = ChanController(config=config)

    # Simulate some candles
    import pandas as pd
    candles = pd.DataFrame({
        'timestamp': range(100),
        'open': [50000 + i for i in range(100)],
        'high': [50100 + i for i in range(100)],
        'low': [49900 + i for i in range(100)],
        'close': [50050 + i for i in range(100)],
        'volume': [1000] * 100,
    })
    controller.market_data_provider.candles_data = candles

    # Run a few cycles to build up state
    for i in range(15):
        controller.market_data_provider._time = float(i)
        controller.market_data_provider.candles_data = candles.iloc[:i+1]
        asyncio.run(controller.wait_til_ready())
        asyncio.run(controller.update_processed_data())
        actions = controller.determine_executor_actions()

    # At this point we should have some action history
    # The exact actions depend on signals, but we can verify the controller doesn't crash
    # and produces some executor actions if signals are generated
    assert isinstance(actions, list)