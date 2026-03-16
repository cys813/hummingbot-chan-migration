from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


class PositionSide:
    LONG = "LONG"
    SHORT = "SHORT"
    FLAT = "FLAT"


class PositionSource:
    LOCAL = "local"
    EXCHANGE = "exchange"
    UNKNOWN = "unknown"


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
    is_synced: bool = False
    source: str = PositionSource.UNKNOWN
    last_update_timestamp: Optional[int] = None


@dataclass
class OrderState:
    pending_open_order_id: Optional[str] = None
    pending_close_order_id: Optional[str] = None
    last_action: Optional[str] = None
    last_action_timestamp: Optional[int] = None
    awaiting_exchange_confirmation: bool = False
    in_flight_order_id: Optional[str] = None
    in_flight_order_side: Optional[str] = None
    in_flight_reduce_only: bool = False
    order_status: Optional[str] = None
    client_order_id: Optional[str] = None


@dataclass
class StrategyRuntimeState:
    symbol: str
    status: str = "INITIALIZED"
    cooldown_until: Optional[int] = None
    last_error: Optional[str] = None
    connector_status: Optional[str] = None
    sync_stale: bool = True
    last_sync_timestamp: Optional[int] = None
    last_decision_reason: Optional[str] = None
    last_reject_reason: Optional[str] = None
    last_execution_status: Optional[str] = None
    awaiting_position_sync: bool = False
    connector_name: Optional[str] = None
    trading_mode: Optional[str] = None
    exchange_ready: bool = False
    last_connector_error: Optional[str] = None
    last_signal_id: Optional[str] = None
    last_signal_timestamp: Optional[int] = None
    last_signal_source: Optional[str] = None
    last_signal_validation_error: Optional[str] = None
    signal_stale: bool = False
