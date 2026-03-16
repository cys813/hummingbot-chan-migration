from hummingbot_chan.strategy.chan_perp_strategy import ChanPerpStrategy
from hummingbot_chan.strategy.config import StrategyConfig
from hummingbot_chan.signal_engine.stub import StubSignalProvider, Signal
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import PositionState, PositionSide


def test_full_pipeline_open_long_from_flat():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    strategy = ChanPerpStrategy(config=config)

    # Simulate starting flat
    strategy.state_store.save_position_state(
        PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    )

    # Override signal provider to emit LONG
    strategy.signal_provider = StubSignalProvider(
        symbol="BTC-USDT", fixed_signal=Signal.LONG
    )

    # Run one tick
    strategy.on_tick()

    # Verify action resolved to OPEN_LONG and risk allowed it
    assert strategy._current_action == "OPEN_LONG"


def test_full_pipeline_close_on_reverse_signal():
    config = StrategyConfig(
        connector_name="binance_perpetual",
        symbol="BTC-USDT",
        leverage=3,
        position_size=1.0,
    )
    strategy = ChanPerpStrategy(config=config)

    # Simulate starting LONG
    strategy.state_store.save_position_state(
        PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    )

    # Emit SHORT signal (reverse)
    strategy.signal_provider = StubSignalProvider(
        symbol="BTC-USDT", fixed_signal=Signal.SHORT
    )

    strategy.on_tick()

    assert strategy._current_action == "CLOSE_POSITION"
