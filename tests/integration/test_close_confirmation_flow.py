from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.stub import StubSignalProvider, Signal
from hummingbot_chan.state.models import (
    PositionState,
    PositionSide,
    StrategyRuntimeState,
    OrderState,
)
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.connectors.simulated_perp_adapter import SimulatedPerpAdapter
from hummingbot_chan.sync.position_sync import PositionSyncService
from hummingbot_chan.sync.order_sync import OrderSyncService
from hummingbot_chan.connectors.models import ConnectorStatus


def test_reverse_signal_close_confirmation_flow():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    adapter = SimulatedPerpAdapter(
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

    order_state = strategy.state_store.get_order_state()
    assert order_state.awaiting_exchange_confirmation is True
    assert order_state.in_flight_order_id is not None
    assert order_state.in_flight_reduce_only is True

    adapter.simulate_fill(order_state.in_flight_order_id)

    order_sync = OrderSyncService(adapter=adapter, store=strategy.state_store)
    order_sync.sync()

    position_sync.sync()

    order_state_after = strategy.state_store.get_order_state()
    position_state_after = strategy.state_store.get_position_state()

    assert order_state_after.awaiting_exchange_confirmation is False
    assert position_state_after.side == PositionSide.FLAT
    assert position_state_after.size == 0.0
