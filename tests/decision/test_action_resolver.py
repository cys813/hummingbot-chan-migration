from hummingbot_chan.decision.action_resolver import ActionResolver
from hummingbot_chan.decision.context import DecisionContext
from hummingbot_chan.signal_engine.base import Signal, SignalPayload
from hummingbot_chan.state.models import PositionState, PositionSide
from hummingbot_chan.decision.action_types import ActionType
from datetime import datetime


def _make_context(signal: Signal, position_state: PositionState):
    signal_payload = SignalPayload(
        symbol="BTC-USDT", timestamp=datetime.now(), signal=signal, reason="test"
    )
    return DecisionContext(
        signal_state=signal_payload,
        position_state=position_state,
        order_state=None,
        runtime_state=None,
        symbol="BTC-USDT",
        now_ts=1234567890,
    )


def test_resolver_open_long_from_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    action = resolver.resolve(_make_context(Signal.LONG, pos_state))
    assert action == ActionType.OPEN_LONG


def test_resolver_open_short_from_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    action = resolver.resolve(_make_context(Signal.SHORT, pos_state))
    assert action == ActionType.OPEN_SHORT


def test_resolver_close_on_reverse_signal_long_to_short():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    action = resolver.resolve(_make_context(Signal.SHORT, pos_state))
    assert action == ActionType.CLOSE_LONG


def test_resolver_close_on_reverse_signal_short_to_long():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.SHORT, size=1.0)
    action = resolver.resolve(_make_context(Signal.LONG, pos_state))
    assert action == ActionType.CLOSE_SHORT


def test_resolver_close_on_flat_signal():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    action = resolver.resolve(_make_context(Signal.FLAT, pos_state))
    assert action == ActionType.CLOSE_LONG


def test_resolver_no_action_on_hold_when_flat():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.FLAT)
    action = resolver.resolve(_make_context(Signal.HOLD, pos_state))
    assert action == ActionType.NO_ACTION


def test_resolver_no_action_on_hold_when_positioned():
    resolver = ActionResolver()
    pos_state = PositionState(symbol="BTC-USDT", side=PositionSide.LONG, size=1.0)
    action = resolver.resolve(_make_context(Signal.HOLD, pos_state))
    assert action == ActionType.NO_ACTION
