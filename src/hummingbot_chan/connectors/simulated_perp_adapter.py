import time
from typing import Optional, List, Dict
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.connectors.models import (
    ExchangePosition,
    ExchangeOrder,
    ConnectorHealth,
    ConnectorStatus,
)
from hummingbot_chan.connectors.lifecycle import OrderLifecycleStatus


class SimulatedPerpAdapter(PerpAdapter):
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
        self._orders: Dict[str, ExchangeOrder] = {}
        self._order_counter = 0
        self._healthy = healthy
        self._last_sync = int(time.time())

    def fetch_position(self) -> ExchangePosition:
        return self._position

    def fetch_orders(self) -> List[ExchangeOrder]:
        return list(self._orders.values())

    def fetch_order(self, order_id: str) -> Optional[ExchangeOrder]:
        return self._orders.get(order_id)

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
        self._order_counter += 1
        order_id = f"sim_order_{self._order_counter}_{int(time.time() * 1000)}"
        order = ExchangeOrder(
            order_id=order_id,
            symbol=symbol,
            side=side,
            amount=amount,
            price=price,
            status=OrderLifecycleStatus.PENDING_SUBMIT.value,
            reduce_only=reduce_only,
        )
        self._orders[order_id] = order
        order.status = OrderLifecycleStatus.OPEN.value
        return order

    def cancel_order(self, order_id: str) -> bool:
        if order_id in self._orders:
            self._orders[order_id].status = OrderLifecycleStatus.CANCELED.value
            return True
        return False

    def simulate_fill(self, order_id: str):
        if order_id in self._orders:
            order = self._orders[order_id]
            order.status = OrderLifecycleStatus.FILLED.value

            if order.reduce_only:
                current = self._position
                if current.size > 0:
                    self._position = ExchangePosition(
                        symbol=self.symbol,
                        side="FLAT",
                        size=0.0,
                        is_synced=True,
                    )
            else:
                new_size = order.amount
                new_side = "LONG" if order.side == "BUY" else "SHORT"
                self._position = ExchangePosition(
                    symbol=self.symbol,
                    side=new_side,
                    size=new_size,
                    entry_price=order.price,
                    is_synced=True,
                )

    def set_position(self, side: str, size: float, price: Optional[float] = None):
        self._position = ExchangePosition(
            symbol=self.symbol,
            side=side,
            size=size,
            entry_price=price,
            is_synced=True,
        )
        self._last_sync = int(time.time())
