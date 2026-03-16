from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.stub import StubSignalProvider, Signal
from hummingbot_chan.state.models import (
    PositionState,
    PositionSide,
    StrategyRuntimeState,
)
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.connectors.mock_perp_adapter import MockPerpAdapter
from hummingbot_chan.sync.position_sync import PositionSyncService
from hummingbot_chan.connectors.models import ConnectorStatus


def test_full_pipeline_open_long_from_flat():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    strategy = ChanPerpStrategy(config=config)

    strategy.state_store.save_position_state(
        PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    )

    strategy.signal_provider = StubSignalProvider(
        symbol="BTC-USDT", fixed_signal=Signal.LONG
    )

    strategy.on_tick()

    assert strategy._current_result.action == ActionType.OPEN_LONG
    assert strategy._current_result.guard_passed is True
    assert strategy._current_result.risk_passed is True


def test_full_pipeline_close_on_reverse_signal():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    strategy = ChanPerpStrategy(config=config)

    strategy.state_store.save_position_state(
        PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    )

    strategy.signal_provider = StubSignalProvider(
        symbol="BTC-USDT", fixed_signal=Signal.SHORT
    )

    strategy.on_tick()

    assert strategy._current_result.action == ActionType.CLOSE_LONG


def test_sync_aware_reverse_signal_close():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    adapter = MockPerpAdapter(
        symbol="BTC-USDT",
        initial_side="LONG",
        initial_size=1.0,
        initial_price=50000.0,
        healthy=True,
    )
    strategy = ChanPerpStrategy(config=config, adapter=adapter)

    position_sync = PositionSyncService(adapter=adapter, store=strategy.state_store)
    position_sync.sync()

    runtime_state = StrategyRuntimeState(
        symbol="BTC-USDT",
        connector_status=ConnectorStatus.HEALTHY.value,
        sync_stale=False,
    )
    strategy.state_store.save_runtime_state(runtime_state)

    strategy.signal_provider = StubSignalProvider(
        symbol="BTC-USDT", fixed_signal=Signal.SHORT
    )

    strategy.on_tick()

    assert strategy._current_result.action == ActionType.CLOSE_LONG
    assert strategy._current_result.order_intent is not None
    assert strategy._current_result.order_intent["reduce_only"] is True


def test_controller_blocks_when_connector_unhealthy():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    adapter = MockPerpAdapter(
        symbol="BTC-USDT",
        initial_side="LONG",
        initial_size=1.0,
        healthy=False,
    )
    strategy = ChanPerpStrategy(config=config, adapter=adapter)

    position_sync = PositionSyncService(adapter=adapter, store=strategy.state_store)
    position_sync.sync()

    runtime_state = StrategyRuntimeState(
        symbol="BTC-USDT",
        connector_status=ConnectorStatus.UNAVAILABLE.value,
        sync_stale=False,
    )
    strategy.state_store.save_runtime_state(runtime_state)

    strategy.signal_provider = StubSignalProvider(
        symbol="BTC-USDT", fixed_signal=Signal.LONG
    )

    strategy.on_tick()

    assert strategy._current_result.action == ActionType.NO_ACTION
    assert "connector" in strategy._current_result.decision_reason.lower()
