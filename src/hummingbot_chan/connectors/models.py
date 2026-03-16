from dataclasses import dataclass
from enum import Enum
from typing import Optional


class ConnectorStatus(Enum):
    HEALTHY = "HEALTHY"
    DEGRADED = "DEGRADED"
    UNAVAILABLE = "UNAVAILABLE"


class ExchangePosition:
    def __init__(
        self,
        symbol: str,
        side: str = "FLAT",
        size: float = 0.0,
        entry_price: Optional[float] = None,
        unrealized_pnl: Optional[float] = None,
        is_synced: bool = False,
    ):
        self.symbol = symbol
        self.side = side
        self.size = size
        self.entry_price = entry_price
        self.unrealized_pnl = unrealized_pnl
        self.is_synced = is_synced


class ExchangeOrder:
    def __init__(
        self,
        order_id: str,
        symbol: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        status: str = "PENDING",
        reduce_only: bool = False,
    ):
        self.order_id = order_id
        self.symbol = symbol
        self.side = side
        self.amount = amount
        self.price = price
        self.status = status
        self.reduce_only = reduce_only


@dataclass
class ConnectorHealth:
    status: ConnectorStatus
    last_sync_timestamp: Optional[int] = None
    error_message: Optional[str] = None
