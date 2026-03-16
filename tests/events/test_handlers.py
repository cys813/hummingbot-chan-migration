from hummingbot_chan.events.types import EventType, StrategyEvent


def test_strategy_event_wraps_event_type():
    event = StrategyEvent(type=EventType.POSITION_SYNCED)
    assert event.type == EventType.POSITION_SYNCED
