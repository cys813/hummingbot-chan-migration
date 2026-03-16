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


def test_strategy_runtime_state_has_signal_ingestion_fields():
    state = StrategyRuntimeState(symbol="BTC-USDT")
    assert state.last_signal_id is None
    assert state.last_signal_timestamp is None
    assert state.last_signal_source is None
    assert state.last_signal_validation_error is None
    assert state.signal_stale is False


def test_strategy_runtime_state_tracks_signal_ingestion():
    state = StrategyRuntimeState(
        symbol="BTC-USDT",
        last_signal_id="sig-123",
        last_signal_timestamp=9999999999,
        last_signal_source="chan",
        signal_stale=False,
    )
    assert state.last_signal_id == "sig-123"
    assert state.last_signal_timestamp == 9999999999
    assert state.last_signal_source == "chan"
    assert state.signal_stale is False


def test_strategy_runtime_state_tracks_validation_error():
    state = StrategyRuntimeState(
        symbol="BTC-USDT",
        last_signal_validation_error="symbol mismatch",
        signal_stale=True,
    )
    assert state.last_signal_validation_error == "symbol mismatch"
    assert state.signal_stale is True
