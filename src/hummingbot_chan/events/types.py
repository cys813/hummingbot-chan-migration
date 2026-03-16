from enum import Enum
from dataclasses import dataclass
from typing import Optional, Any


class EventType(Enum):
    POSITION_SYNCED = "POSITION_SYNCED"
    ORDER_SUBMITTED = "ORDER_SUBMITTED"
    ORDER_OPENED = "ORDER_OPENED"
    ORDER_FILLED = "ORDER_FILLED"
    ORDER_CANCELED = "ORDER_CANCELED"
    ORDER_REJECTED = "ORDER_REJECTED"
    ORDER_FAILED = "ORDER_FAILED"
    CONNECTOR_HEALTHY = "CONNECTOR_HEALTHY"
    CONNECTOR_UNHEALTHY = "CONNECTOR_UNHEALTHY"
    SIGNAL_RECEIVED = "SIGNAL_RECEIVED"
    DECISION_MADE = "DECISION_MADE"


@dataclass
class StrategyEvent:
    type: EventType
    timestamp: Optional[int] = None
    data: Optional[Any] = None
    reason: Optional[str] = None
