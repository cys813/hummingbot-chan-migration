from typing import Callable, List
from hummingbot_chan.events.types import StrategyEvent, EventType


class EventHandler:
    def __init__(self):
        self._handlers: List[Callable[[StrategyEvent], None]] = []

    def register(self, handler: Callable[[StrategyEvent], None]):
        self._handlers.append(handler)

    def emit(self, event: StrategyEvent):
        for handler in self._handlers:
            handler(event)
