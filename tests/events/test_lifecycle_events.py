from hummingbot_chan.events.types import EventType, StrategyEvent


def test_order_lifecycle_event_types():
    assert EventType.ORDER_OPENED.value == "ORDER_OPENED"
    assert EventType.ORDER_FILLED.value == "ORDER_FILLED"
    assert EventType.ORDER_CANCELED.value == "ORDER_CANCELED"
    assert EventType.ORDER_REJECTED.value == "ORDER_REJECTED"


def test_strategy_event_carries_order_data():
    event = StrategyEvent(
        type=EventType.ORDER_FILLED, data={"order_id": "123", "side": "BUY"}
    )
    assert event.type == EventType.ORDER_FILLED
    assert event.data["order_id"] == "123"
