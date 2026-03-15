from enum import Enum
from dataclasses import dataclass
from datetime import datetime
from typing import Optional


class Signal(Enum):
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"
    HOLD = "HOLD"


@dataclass
class SignalPayload:
    symbol: str
    timestamp: datetime
    signal: Signal
    reason: str
    confidence: Optional[float] = None
