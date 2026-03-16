from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.strategy.mode import TradingMode
from hummingbot_chan.strategy.runtime_binding import RuntimeBinding
from hummingbot_chan.signal_engine.stub import StubSignalProvider, Signal
from hummingbot_chan.state.models import (
    PositionState,
    PositionSide,
    StrategyRuntimeState,
)
from hummingbot_chan.decision.action_types import ActionType
from hummingbot_chan.connectors.simulated_perp_adapter import SimulatedPerpAdapter
from hummingbot_chan.sync.position_sync import PositionSyncService
from hummingbot_chan.sync.order_sync import OrderSyncService
from hummingbot_chan.connectors.models import ConnectorStatus
from hummingbot_chan.events.translator import EventTranslator


def test_paper_mode_event_translation_flow():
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

    runtime_binding = RuntimeBinding(
        symbol="BTC-USDT",
        mode=TradingMode.PAPER,
        adapter=adapter,
    )

    assert runtime_binding.is_paper_mode() is True
    assert runtime_binding.symbol == "BTC-USDT"

    position_sync = PositionSyncService(adapter=adapter, store=strategy.state_store)
    position_sync.sync()

    runtime_state = StrategyRuntimeState(
        symbol="BTC-USDT",
        connector_status=ConnectorStatus.HEALTHY.value,
        sync_stale=False,
        trading_mode=TradingMode.PAPER.value,
        exchange_ready=True,
    )
    strategy.state_store.save_runtime_state(runtime_state)

    translator = EventTranslator()
    event = translator.translate({"type": "filled", "order_id": "test123"})
    assert event.type.value == "ORDER_FILLED"


def test_paper_mode_reverse_close_only_integration():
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

    runtime_binding = RuntimeBinding(
        symbol="BTC-USDT",
        mode=TradingMode.PAPER,
        adapter=adapter,
    )
    assert runtime_binding.is_paper_mode() is True

    position_sync = PositionSyncService(adapter=adapter, store=strategy.state_store)
    position_sync.sync()

    runtime_state = StrategyRuntimeState(
        symbol="BTC-USDT",
        connector_status=ConnectorStatus.HEALTHY.value,
        sync_stale=False,
        trading_mode=TradingMode.PAPER.value,
        exchange_ready=True,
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
