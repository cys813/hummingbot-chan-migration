import time
from typing import Optional, List
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.connectors.models import (
    ExchangePosition,
    ExchangeOrder,
    ConnectorHealth,
    ConnectorStatus,
)


class MockPerpAdapter(PerpAdapter):
    def __init__(
        self,
        symbol: str,
        initial_side: str = "FLAT",
        initial_size: float = 0.0,
        initial_price: Optional[float] = None,
        healthy: bool = True,
    ):
        self.symbol = symbol
        self._position = ExchangePosition(
            symbol=symbol,
            side=initial_side,
            size=initial_size,
            entry_price=initial_price,
            is_synced=True,
        )
        self._orders: List[ExchangeOrder] = []
        self._healthy = healthy
        self._last_sync = int(time.time())

    def fetch_position(self) -> ExchangePosition:
        return self._position

    def fetch_orders(self) -> List[ExchangeOrder]:
        return self._orders

    def fetch_health(self) -> ConnectorHealth:
        if self._healthy:
            return ConnectorHealth(
                status=ConnectorStatus.HEALTHY,
                last_sync_timestamp=self._last_sync,
            )
        return ConnectorHealth(
            status=ConnectorStatus.UNAVAILABLE,
            last_sync_timestamp=self._last_sync,
            error_message="Adapter marked unhealthy",
        )

    def submit_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        reduce_only: bool = False,
    ) -> ExchangeOrder:
        order = ExchangeOrder(
            order_id=f"mock_order_{int(time.time() * 1000)}",
            symbol=symbol,
            side=side,
            amount=amount,
            price=price,
            status="SUBMITTED",
            reduce_only=reduce_only,
        )
        self._orders.append(order)
        return order

    def cancel_order(self, order_id: str) -> bool:
        for order in self._orders:
            if order.order_id == order_id:
                order.status = "CANCELLED"
                return True
        return False

    def set_position(self, side: str, size: float, price: Optional[float] = None):
        self._position = ExchangePosition(
            symbol=self.symbol,
            side=side,
            size=size,
            entry_price=price,
            is_synced=True,
        )
        self._last_sync = int(time.time())
