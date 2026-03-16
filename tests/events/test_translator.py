from hummingbot_chan.events.translator import EventTranslator
from hummingbot_chan.events.types import EventType


def test_translator_maps_fill_like_payload_to_order_filled_event():
    translator = EventTranslator()
    event = translator.translate({"type": "filled", "order_id": "abc"})
    assert event.type == EventType.ORDER_FILLED
