from typing import Dict, Any
from hummingbot_chan.events.types import EventType, StrategyEvent


class EventTranslator:
    def __init__(self):
        self._mappings = {
            "filled": EventType.ORDER_FILLED,
            "fill": EventType.ORDER_FILLED,
            "canceled": EventType.ORDER_CANCELED,
            "cancelled": EventType.ORDER_CANCELED,
            "cancel": EventType.ORDER_CANCELED,
            "rejected": EventType.ORDER_REJECTED,
            "reject": EventType.ORDER_REJECTED,
            "opened": EventType.ORDER_OPENED,
            "open": EventType.ORDER_OPENED,
            "submitted": EventType.ORDER_SUBMITTED,
            "submit": EventType.ORDER_SUBMITTED,
            "position_synced": EventType.POSITION_SYNCED,
        }

    def translate(self, payload: Dict[str, Any]) -> StrategyEvent:
        event_type_str = payload.get("type", "").lower()
        event_type = self._mappings.get(event_type_str, EventType.ORDER_SUBMITTED)

        return StrategyEvent(
            type=event_type,
            data=payload,
        )
