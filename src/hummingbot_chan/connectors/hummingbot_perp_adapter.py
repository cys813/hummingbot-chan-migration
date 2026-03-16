from typing import Optional, List, Any
from hummingbot_chan.connectors.perp_adapter import PerpAdapter
from hummingbot_chan.connectors.models import (
    ExchangePosition,
    ExchangeOrder,
    ConnectorHealth,
    ConnectorStatus,
)


class HummingbotPerpAdapter(PerpAdapter):
    def __init__(self, connector: Any, symbol: str):
        self.connector = connector
        self.symbol = symbol

    def fetch_position(self) -> ExchangePosition:
        position = getattr(self.connector, "position", None)
        if position is None:
            return ExchangePosition(symbol=self.symbol, is_synced=False)

        return ExchangePosition(
            symbol=self.symbol,
            side=getattr(position, "side", "FLAT"),
            size=getattr(position, "size", 0.0),
            entry_price=getattr(position, "entry_price", None),
            is_synced=True,
        )

    def fetch_orders(self) -> List[ExchangeOrder]:
        orders = getattr(self.connector, "orders", [])
        result = []
        for order in orders:
            result.append(
                ExchangeOrder(
                    order_id=getattr(order, "order_id", "unknown"),
                    symbol=self.symbol,
                    side=getattr(order, "side", "BUY"),
                    amount=getattr(order, "amount", 0.0),
                    price=getattr(order, "price", None),
                    status=getattr(order, "status", "UNKNOWN"),
                    reduce_only=getattr(order, "reduce_only", False),
                )
            )
        return result

    def fetch_health(self) -> ConnectorHealth:
        healthy = getattr(self.connector, "is_ready", lambda: True)()
        if healthy:
            return ConnectorHealth(status=ConnectorStatus.HEALTHY)
        return ConnectorHealth(
            status=ConnectorStatus.UNAVAILABLE,
            error_message=getattr(self.connector, "last_error", "Unknown error"),
        )

    def submit_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        reduce_only: bool = False,
    ) -> ExchangeOrder:
        submit_fn = getattr(self.connector, "submit_order", None)
        if submit_fn is None:
            return ExchangeOrder(
                order_id="unknown",
                symbol=symbol,
                side=side,
                amount=amount,
                price=price,
                status="ERROR",
                reduce_only=reduce_only,
            )

        result = submit_fn(
            symbol=symbol,
            side=side,
            amount=amount,
            price=price,
            reduce_only=reduce_only,
        )
        return ExchangeOrder(
            order_id=getattr(result, "order_id", "unknown"),
            symbol=symbol,
            side=side,
            amount=amount,
            price=price,
            status="SUBMITTED",
            reduce_only=reduce_only,
        )

    def cancel_order(self, order_id: str) -> bool:
        cancel_fn = getattr(self.connector, "cancel_order", None)
        if cancel_fn is None:
            return False
        return cancel_fn(order_id) is True
