from abc import ABC, abstractmethod
from typing import Optional, List
from hummingbot_chan.connectors.models import (
    ExchangePosition,
    ExchangeOrder,
    ConnectorHealth,
    ConnectorStatus,
)


class PerpAdapter(ABC):
    @abstractmethod
    def fetch_position(self) -> ExchangePosition:
        pass

    @abstractmethod
    def fetch_orders(self) -> List[ExchangeOrder]:
        pass

    @abstractmethod
    def fetch_health(self) -> ConnectorHealth:
        pass

    @abstractmethod
    def submit_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: Optional[float] = None,
        reduce_only: bool = False,
    ) -> ExchangeOrder:
        pass

    @abstractmethod
    def cancel_order(self, order_id: str) -> bool:
        pass
