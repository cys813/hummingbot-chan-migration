from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


class PositionSide:
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"


@dataclass
class SignalState:
    last_signal: str
    signal_timestamp: int
    reason: str


@dataclass
class PositionState:
    symbol: str
    side: str = PositionSide.FLAT
    size: float = 0.0
    entry_price: Optional[float] = None
    leverage: Optional[int] = None


@dataclass
class OrderState:
    pending_open_order_id: Optional[str] = None
    pending_close_order_id: Optional[str] = None
    last_action: Optional[str] = None
    last_action_timestamp: Optional[int] = None


@dataclass
class StrategyRuntimeState:
    symbol: str
    status: str = "INITIALIZED"
    cooldown_until: Optional[int] = None
    last_error: Optional[str] = None
