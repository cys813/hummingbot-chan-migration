from hummingbot_chan.state.models import (
    SignalState,
    PositionState,
    OrderState,
    StrategyRuntimeState,
    PositionSide,
    PositionSource,
)


def test_signal_state_creation():
    state = SignalState(last_signal="LONG", signal_timestamp=1234567890, reason="test")
    assert state.last_signal == "LONG"


def test_position_state_defaults_to_flat():
    state = PositionState(symbol="BTC-USDT")
    assert state.side == PositionSide.FLAT
    assert state.size == 0.0


def test_position_state_supports_sync_metadata():
    state = PositionState(symbol="BTC-USDT")
    assert state.is_synced is False
    assert state.source == PositionSource.UNKNOWN


def test_order_state_tracking():
    state = OrderState()
    assert state.pending_open_order_id is None
    assert state.pending_close_order_id is None


def test_order_state_has_confirmation_flag():
    state = OrderState()
    assert state.awaiting_exchange_confirmation is False


def test_strategy_runtime_state_creation():
    state = StrategyRuntimeState(symbol="BTC-USDT")
    assert state.symbol == "BTC-USDT"
    assert state.status == "INITIALIZED"


def test_strategy_runtime_state_has_sync_fields():
    state = StrategyRuntimeState(symbol="BTC-USDT")
    assert state.sync_stale is True
    assert state.connector_status is None
