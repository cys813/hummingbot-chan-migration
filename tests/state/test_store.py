from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import SignalState, PositionState


def test_state_store_initialization():
    store = StateStore()
    assert store.get_signal_state() is None
    assert store.get_position_state() is None


def test_state_store_save_and_retrieve():
    store = StateStore()
    signal_state = SignalState(last_signal="LONG", signal_timestamp=123, reason="test")
    store.save_signal_state(signal_state)
    retrieved = store.get_signal_state()
    assert retrieved.last_signal == "LONG"


def test_position_state_update():
    store = StateStore()
    pos_state = PositionState(symbol="BTC-USDT", side="LONG", size=1.5)
    store.save_position_state(pos_state)
    assert store.get_position_state().side == "LONG"
    assert store.get_position_state().size == 1.5
