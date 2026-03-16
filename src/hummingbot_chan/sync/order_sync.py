import time
from typing import Optional
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.state.store import StateStore
from hummingbot_chan.state.models import OrderState


class OrderSyncService:
    def __init__(self, adapter: PerpAdapter, store: StateStore):
        self.adapter = adapter
        self.store = store

    def sync(self):
        exchange_orders = self.adapter.fetch_orders()
        pending_open = None
        pending_close = None
        in_flight = None
        in_flight_side = None
        in_flight_reduce_only = False

        for order in exchange_orders:
            if order.status in ("SUBMITTED", "PENDING", "PARTIALLY_FILLED"):
                if order.reduce_only:
                    pending_close = order.order_id
                else:
                    pending_open = order.order_id
                in_flight = order.order_id
                in_flight_side = order.side
                in_flight_reduce_only = order.reduce_only

        order_state = OrderState(
            pending_open_order_id=pending_open,
            pending_close_order_id=pending_close,
            in_flight_order_id=in_flight,
            in_flight_order_side=in_flight_side,
            in_flight_reduce_only=in_flight_reduce_only,
            awaiting_exchange_confirmation=in_flight is not None,
            last_action_timestamp=int(time.time()),
        )
        self.store.save_order_state(order_state)
