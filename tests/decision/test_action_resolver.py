from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.signal_engine.base import Signal
from hummingbot_chan.state.models import PositionState, PositionSide


def test_resolver_open_long_from_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    signal = Signal.LONG
    action = resolver.resolve(signal, pos_state)
    assert action == "OPEN_LONG"


def test_resolver_open_short_from_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    signal = Signal.SHORT
    action = resolver.resolve(signal, pos_state)
    assert action == "OPEN_SHORT"


def test_resolver_close_on_reverse_signal_long_to_short():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    signal = Signal.SHORT
    action = resolver.resolve(signal, pos_state)
    assert action == "CLOSE_POSITION"


def test_resolver_close_on_reverse_signal_short_to_long():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.SHORT, size=1.0)
    signal = Signal.LONG
    action = resolver.resolve(signal, pos_state)
    assert action == "CLOSE_POSITION"


def test_resolver_close_on_flat_signal():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    signal = Signal.FLAT
    action = resolver.resolve(signal, pos_state)
    assert action == "CLOSE_POSITION"


def test_resolver_no_action_on_hold_when_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    signal = Signal.HOLD
    action = resolver.resolve(signal, pos_state)
    assert action == "NO_ACTION"


def test_resolver_no_action_on_hold_when_positioned():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    signal = Signal.HOLD
    action = resolver.resolve(signal, pos_state)
    assert action == "NO_ACTION"
