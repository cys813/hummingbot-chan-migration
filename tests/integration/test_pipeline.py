from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.stub import StubSignalProvider, Signal
from hummingbot_chan.state.models import PositionState, PositionSide
from hummingbot_chan.decision.action_types import ActionType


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
